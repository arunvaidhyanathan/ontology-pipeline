//! mailparse: walk a maildir tree and write one JSON object per message to stdout or a file.
//!
//! Enron mailboxes are folders of RFC 5322 files (`lay-k/inbox/1.`). Dotfiles such as
//! `.DS_Store` are skipped. The message id is a SHA-256 over sender, date, subject and body, so the copies of
//! one email that Enron keeps in several folders (inbox, all_documents, discussion_threads) share one id and
//! load once. Re-runs are idempotent for the same reason.

use std::fs;
use std::io::{BufWriter, Write};
use std::path::{Path, PathBuf};
use std::sync::Mutex;

use clap::Parser;
use mail_parser::{Address, HeaderValue, MessageParser};
use rayon::prelude::*;
use serde::Serialize;
use sha2::{Digest, Sha256};
use walkdir::WalkDir;

#[derive(Parser)]
#[command(about = "Parse a maildir tree into JSON lines")]
struct Args {
    /// Root folder that holds one folder per mailbox (for example enron_maildir).
    root: PathBuf,
    /// Only these mailboxes (comma separated). Default: all.
    #[arg(long, value_delimiter = ',')]
    mailboxes: Vec<String>,
    /// Stop after this many messages (0 = no limit).
    #[arg(long, default_value_t = 0)]
    limit: usize,
    /// Output file. Default: stdout.
    #[arg(long)]
    out: Option<PathBuf>,
}

#[derive(Serialize)]
struct Party {
    name: Option<String>,
    email: String,
}

#[derive(Serialize)]
struct Record {
    id: String,
    mailbox: String,
    folder: String,
    path: String,
    message_id: Option<String>,
    date: Option<String>,
    subject: Option<String>,
    from: Option<Party>,
    to: Vec<Party>,
    cc: Vec<Party>,
    bcc: Vec<Party>,
    body: String,
}

fn parties(addr: Option<&Address>) -> Vec<Party> {
    let Some(addr) = addr else { return Vec::new() };
    addr.iter()
        .filter_map(|a| {
            let email = a.address.as_deref()?.trim().trim_matches(|c| c == '<' || c == '>' || c == '\'').to_lowercase();
            if !email.contains('@') {
                return None;
            }
            let name = a.name.as_deref().map(str::trim).filter(|n| !n.is_empty()).map(String::from);
            Some(Party { name, email })
        })
        .collect()
}

/// Enron keeps display names in X-From / X-To; use X-From when From has no name.
fn x_header(raw: &mail_parser::Message, name: &str) -> Option<String> {
    match raw.header(name)? {
        HeaderValue::Text(t) => Some(t.trim().to_string()).filter(|s| !s.is_empty()),
        _ => None,
    }
}

fn clean_name(s: &str) -> String {
    // "Skilling, Jeff </O=ENRON/OU=NA/CN=RECIPIENTS/CN=JSKILLIN>" -> "Jeff Skilling"
    let base = s.split('<').next().unwrap_or(s).trim().trim_matches('"').trim();
    match base.split_once(',') {
        Some((last, first)) if !first.trim().is_empty() && !last.contains('@') => {
            format!("{} {}", first.trim(), last.trim())
        }
        _ => base.to_string(),
    }
}

fn parse(root: &Path, path: &Path, parser: &MessageParser) -> Option<Record> {
    let bytes = fs::read(path).ok()?;
    let msg = parser.parse(&bytes)?;
    let rel = path.strip_prefix(root).ok()?;
    let mut parts = rel.components().map(|c| c.as_os_str().to_string_lossy().to_string());
    let mailbox = parts.next()?;
    let rest: Vec<String> = parts.collect();
    let folder = rest[..rest.len().saturating_sub(1)].join("/");

    let mut from = parties(msg.from()).into_iter().next();
    if let (Some(f), Some(x)) = (from.as_mut(), x_header(&msg, "X-From")) {
        if f.name.is_none() {
            let n = clean_name(&x);
            if !n.is_empty() && !n.contains('@') {
                f.name = Some(n);
            }
        }
    }
    let date = msg.date().map(|d| d.to_rfc3339());
    let subject = msg.subject().map(|s| s.trim().to_string());
    let body = msg.body_text(0).map(|b| b.to_string()).unwrap_or_default();
    let mut h = Sha256::new();
    for part in [from.as_ref().map(|f| f.email.as_str()).unwrap_or(""), date.as_deref().unwrap_or(""),
                 subject.as_deref().unwrap_or(""), body.trim()] {
        h.update(part.as_bytes());
        h.update([0u8]);
    }
    Some(Record {
        id: hex::encode(h.finalize()),
        mailbox,
        folder,
        path: rel.to_string_lossy().to_string(),
        message_id: msg.message_id().map(String::from),
        date,
        subject,
        from,
        to: parties(msg.to()),
        cc: parties(msg.cc()),
        bcc: parties(msg.bcc()),
        body,
    })
}

fn main() -> std::io::Result<()> {
    let args = Args::parse();
    let wanted = |name: &str| args.mailboxes.is_empty() || args.mailboxes.iter().any(|m| m == name);

    let mut files: Vec<PathBuf> = WalkDir::new(&args.root)
        .min_depth(2)
        .into_iter()
        .filter_entry(|e| !e.file_name().to_string_lossy().starts_with('.'))
        .filter_map(Result::ok)
        .filter(|e| e.file_type().is_file())
        .filter(|e| {
            e.path().strip_prefix(&args.root).ok()
                .and_then(|r| r.components().next())
                .map(|c| wanted(&c.as_os_str().to_string_lossy()))
                .unwrap_or(false)
        })
        .map(|e| e.into_path())
        .collect();
    files.sort();
    if args.limit > 0 {
        files.truncate(args.limit);
    }

    let sink: Box<dyn Write + Send> = match &args.out {
        Some(p) => Box::new(fs::File::create(p)?),
        None => Box::new(std::io::stdout()),
    };
    let out = Mutex::new(BufWriter::new(sink));
    let parser = MessageParser::default();
    let failed = std::sync::atomic::AtomicUsize::new(0);

    files.par_iter().for_each(|path| match parse(&args.root, path, &parser) {
        Some(rec) => {
            let line = serde_json::to_string(&rec).expect("serializable");
            let mut w = out.lock().unwrap();
            let _ = writeln!(w, "{line}");
        }
        None => {
            failed.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
        }
    });
    out.lock().unwrap().flush()?;
    let failed = failed.into_inner();
    eprintln!("parsed={} failed={}", files.len() - failed, failed);
    Ok(())
}

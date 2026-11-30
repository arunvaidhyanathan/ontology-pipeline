package io.ontology.cases.workflow;

import java.util.List;
import java.util.Map;
import java.util.Optional;

/** The user tasks of case-lifecycle.bpmn20.xml: who acts on each one and which outcomes it offers. */
public final class TaskCatalog {

    public record Outcome(String id, String label, boolean requiresReason) {
    }

    public record TaskSpec(String key, String role, String description, List<Outcome> outcomes) {
        public Optional<Outcome> outcome(String id) {
            return outcomes.stream().filter(o -> o.id().equals(id)).findFirst();
        }
    }

    private static final Map<String, TaskSpec> TASKS = Map.of(
            "approveLegalBasis", new TaskSpec("approveLegalBasis", "CASE_MANAGER",
                    "Check the legal basis reference before any data is collected.",
                    List.of(new Outcome("approve", "Approve", false), new Outcome("reject", "Reject", true))),
            "confirmCollection", new TaskSpec("confirmCollection", "CASE_MANAGER",
                    "Ingestion finished. Confirm the collection, or collect more data.",
                    List.of(new Outcome("complete", "Collection complete", false),
                            new Outcome("more", "Collect more", false))),
            "reviewSignOff", new TaskSpec("reviewSignOff", "COUNSEL",
                    "Review the graph and search results, then sign off or send back.",
                    List.of(new Outcome("sign_off", "Sign off", false), new Outcome("reopen", "Reopen collection", true))),
            "closeCase", new TaskSpec("closeCase", "CASE_MANAGER", "Close the case.",
                    List.of(new Outcome("close", "Close case", false))),
            "archiveCase", new TaskSpec("archiveCase", "CASE_MANAGER", "Archive the closed case.",
                    List.of(new Outcome("archive", "Archive", false))));

    public static final List<String> STATES = List.of("DRAFT", "OPEN", "COLLECTING", "REVIEW", "CLOSED", "ARCHIVED");

    private TaskCatalog() {
    }

    public static TaskSpec of(String key) {
        TaskSpec spec = TASKS.get(key);
        if (spec == null) {
            throw new IllegalStateException("Task not in catalog: " + key);
        }
        return spec;
    }
}

package io.ontology.cases.cases;

import java.sql.ResultSet;
import java.sql.SQLException;
import java.time.OffsetDateTime;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Repository;

/** app.cases and app.case_events. The schema is owned by Liquibase (db/changelog). */
@Repository
public class CaseRepository {

    private static final String SELECT = """
            select c.*,
                   (select count(*) from docs.messages m where m.case_id = c.id) as messages,
                   (select count(*) from docs.entities e where e.case_id = c.id) as entities
            from app.cases c""";

    private final JdbcClient jdbc;

    public CaseRepository(JdbcClient jdbc) {
        this.jdbc = jdbc;
    }

    public List<CaseRecord> list() {
        return jdbc.sql(SELECT + " order by c.created_at desc").query(CaseRepository::map).list();
    }

    public Optional<CaseRecord> find(UUID id) {
        return jdbc.sql(SELECT + " where c.id = :id").param("id", id).query(CaseRepository::map).optional();
    }

    public UUID insert(String name, String description, String legalBasisRef, String createdBy) {
        return jdbc.sql("""
                insert into app.cases (name, description, legal_basis_ref, created_by)
                values (:name, :description, :ref, :by) returning id""")
                .param("name", name).param("description", description).param("ref", legalBasisRef)
                .param("by", createdBy).query(UUID.class).single();
    }

    public void setProcess(UUID id, String processId) {
        jdbc.sql("update app.cases set process_id = :p where id = :id").param("p", processId).param("id", id).update();
    }

    public void setStatus(UUID id, String status) {
        jdbc.sql("update app.cases set status = :s, updated_at = now() where id = :id")
                .param("s", status).param("id", id).update();
    }

    public void event(UUID caseId, String key, String type, String state, String task, String outcome,
                      String reason, String actor) {
        jdbc.sql("""
                insert into app.case_events (case_id, event_key, type, state, task_key, outcome, reason, actor)
                values (:c, :k, :t, :s, :task, :o, :r, :a) on conflict (event_key) do nothing""")
                .param("c", caseId).param("k", key).param("t", type).param("s", state).param("task", task)
                .param("o", outcome).param("r", reason).param("a", actor).update();
    }

    public List<CaseEvent> events(UUID caseId) {
        return jdbc.sql("select * from app.case_events where case_id = :c order by at, id").param("c", caseId)
                .query((rs, i) -> new CaseEvent(rs.getString("type"), rs.getString("state"), rs.getString("task_key"),
                        rs.getString("outcome"), rs.getString("reason"), rs.getString("actor"),
                        rs.getObject("at", OffsetDateTime.class)))
                .list();
    }

    private static CaseRecord map(ResultSet rs, int row) throws SQLException {
        return new CaseRecord(rs.getObject("id", UUID.class), rs.getString("name"), rs.getString("description"),
                rs.getString("legal_basis_ref"), rs.getString("status"), rs.getString("created_by"),
                rs.getObject("created_at", OffsetDateTime.class), rs.getObject("updated_at", OffsetDateTime.class),
                rs.getLong("messages"), rs.getLong("entities"));
    }

    public record CaseEvent(String type, String state, String task, String outcome, String reason, String actor,
                            OffsetDateTime at) {
    }
}

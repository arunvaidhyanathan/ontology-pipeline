package io.ontology.cases.cases;

import io.ontology.cases.api.ApiException;
import io.ontology.cases.workflow.WorkflowService;
import java.util.List;
import java.util.UUID;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class CaseService {

    private final CaseRepository cases;
    private final WorkflowService workflow;

    public CaseService(CaseRepository cases, WorkflowService workflow) {
        this.cases = cases;
        this.workflow = workflow;
    }

    public List<CaseRecord> list() {
        return cases.list();
    }

    public CaseRecord get(UUID id) {
        return cases.find(id).orElseThrow(() -> ApiException.notFound("Case"));
    }

    /** Creates the case and starts its lifecycle in one transaction. */
    @Transactional
    public CaseRecord create(String name, String description, String legalBasisRef, String actor) {
        UUID id = cases.insert(name.strip(), description == null ? "" : description.strip(), legalBasisRef.strip(), actor);
        workflow.start(id, actor);
        return get(id);
    }
}

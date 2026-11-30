package io.ontology.cases.workflow;

import io.ontology.cases.cases.CaseRepository;
import java.util.UUID;
import org.flowable.engine.delegate.DelegateExecution;
import org.springframework.stereotype.Component;

/** Called from the BPMN service tasks: ${caseState.apply(execution, 'OPEN')}. Runs in the engine's transaction. */
@Component("caseState")
public class CaseState {

    private final CaseRepository cases;

    public CaseState(CaseRepository cases) {
        this.cases = cases;
    }

    public void apply(DelegateExecution execution, String state) {
        UUID caseId = UUID.fromString(execution.getProcessInstanceBusinessKey());
        Object actor = execution.getVariable(Vars.ACTOR);
        cases.setStatus(caseId, state);
        cases.event(caseId, execution.getProcessInstanceId() + ":" + execution.getCurrentActivityId() + ":"
                        + UUID.randomUUID(), "STATE_CHANGED", state, null, null, null,
                actor == null ? "workflow" : actor.toString());
    }
}

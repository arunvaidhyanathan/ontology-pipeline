package io.ontology.cases.workflow;

import io.ontology.cases.api.ApiException;
import io.ontology.cases.cases.CaseRepository;
import io.ontology.cases.workflow.TaskCatalog.Outcome;
import io.ontology.cases.workflow.TaskCatalog.TaskSpec;
import java.util.Collection;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import org.flowable.engine.RuntimeService;
import org.flowable.engine.TaskService;
import org.flowable.engine.runtime.Execution;
import org.flowable.engine.runtime.ProcessInstance;
import org.flowable.eventsubscription.api.EventSubscription;
import org.flowable.task.api.Task;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/** Case lifecycle use cases on the Flowable engine. The case id is the process business key. */
@Service
public class WorkflowService {

    public static final String PROCESS_KEY = "caseLifecycle";
    private static final Map<String, String> MESSAGES = Map.of(
            "SOURCE_STARTED", "SourceStarted", "INGESTION_COMPLETED", "IngestionCompleted");

    private final RuntimeService runtime;
    private final TaskService tasks;
    private final CaseRepository cases;

    public WorkflowService(RuntimeService runtime, TaskService tasks, CaseRepository cases) {
        this.runtime = runtime;
        this.tasks = tasks;
        this.cases = cases;
    }

    public record TaskView(String id, String key, String name, String description, String role, boolean canAct,
                           List<Outcome> outcomes, String caseId) {
    }

    public record WorkflowView(String status, boolean running, List<String> states, List<TaskView> tasks,
                               List<String> waitingFor, List<CaseRepository.CaseEvent> history) {
    }

    @Transactional
    public String start(UUID caseId, String actor) {
        ProcessInstance existing = instance(caseId);
        if (existing != null) {
            return existing.getId();
        }
        String id = runtime.startProcessInstanceByKey(PROCESS_KEY, caseId.toString(), Map.of(Vars.ACTOR, actor)).getId();
        cases.setProcess(caseId, id);
        cases.event(caseId, id + ":started", "STATE_CHANGED", "DRAFT", null, null, null, actor);
        return id;
    }

    public WorkflowView view(UUID caseId, Collection<String> roles) {
        String status = cases.find(caseId).orElseThrow(() -> ApiException.notFound("Case")).status();
        ProcessInstance instance = instance(caseId);
        List<TaskView> open = List.of();
        List<String> waiting = List.of();
        if (instance != null) {
            open = tasks.createTaskQuery().processInstanceId(instance.getId()).orderByTaskCreateTime().asc().list()
                    .stream().map(t -> toView(t, caseId.toString(), roles)).toList();
            waiting = runtime.createEventSubscriptionQuery().processInstanceId(instance.getId()).list()
                    .stream().map(EventSubscription::getEventName).toList();
        }
        return new WorkflowView(status, instance != null, TaskCatalog.STATES, open, waiting, cases.events(caseId));
    }

    public List<TaskView> myTasks(Collection<String> roles) {
        return tasks.createTaskQuery().processDefinitionKey(PROCESS_KEY).active().orderByTaskCreateTime().desc()
                .list().stream()
                .map(t -> toView(t, runtime.createProcessInstanceQuery().processInstanceId(t.getProcessInstanceId())
                        .singleResult().getBusinessKey(), roles))
                .filter(TaskView::canAct).toList();
    }

    @Transactional
    public void complete(UUID caseId, String taskId, String outcomeId, String reason, String actor,
                         Collection<String> roles) {
        ProcessInstance instance = instance(caseId);
        if (instance == null) {
            throw ApiException.notFound("Workflow");
        }
        Task task = tasks.createTaskQuery().taskId(taskId).processInstanceId(instance.getId()).singleResult();
        if (task == null) {
            throw ApiException.notFound("Task");
        }
        TaskSpec spec = TaskCatalog.of(task.getTaskDefinitionKey());
        if (!canAct(spec, roles)) {
            throw ApiException.forbidden("This task is for the role " + spec.role());
        }
        Outcome outcome = spec.outcome(outcomeId)
                .orElseThrow(() -> ApiException.badRequest("unknown_outcome", "Outcome is not valid for this task"));
        String why = reason == null ? "" : reason.strip();
        if (outcome.requiresReason() && why.isEmpty()) {
            throw ApiException.badRequest("reason_required", "A reason is required for this decision");
        }
        cases.event(caseId, instance.getId() + ":task:" + taskId, "TASK_COMPLETED", null, spec.key(), outcome.id(),
                why.isEmpty() ? null : why, actor);
        Map<String, Object> vars = new HashMap<>();
        vars.put(Vars.OUTCOME, outcome.id());
        vars.put(Vars.REASON, why.isEmpty() ? null : why);
        vars.put(Vars.ACTOR, actor);
        tasks.complete(taskId, vars);
    }

    /** Events from pipeline-api. Unknown or out-of-order events are acknowledged and ignored. */
    @Transactional
    public boolean signal(UUID caseId, String type) {
        String message = MESSAGES.get(type);
        if (message == null) {
            throw ApiException.badRequest("unknown_event", "Unknown event type: " + type);
        }
        ProcessInstance instance = instance(caseId);
        if (instance == null) {
            return false;
        }
        Execution waiting = runtime.createExecutionQuery().processInstanceId(instance.getId())
                .messageEventSubscriptionName(message).singleResult();
        if (waiting == null) {
            return false;
        }
        cases.event(caseId, waiting.getId() + ":" + message + ":" + UUID.randomUUID(), "SIGNAL", null, null, type,
                null, "pipeline-api");
        runtime.setVariable(instance.getId(), Vars.ACTOR, "pipeline-api");
        runtime.messageEventReceived(message, waiting.getId());
        return true;
    }

    private ProcessInstance instance(UUID caseId) {
        return runtime.createProcessInstanceQuery().processDefinitionKey(PROCESS_KEY)
                .processInstanceBusinessKey(caseId.toString()).singleResult();
    }

    private static boolean canAct(TaskSpec spec, Collection<String> roles) {
        return roles.contains("ADMIN") || roles.contains(spec.role());
    }

    private static TaskView toView(Task t, String caseId, Collection<String> roles) {
        TaskSpec spec = TaskCatalog.of(t.getTaskDefinitionKey());
        return new TaskView(t.getId(), spec.key(), t.getName(), spec.description(), spec.role(), canAct(spec, roles),
                spec.outcomes(), caseId);
    }
}

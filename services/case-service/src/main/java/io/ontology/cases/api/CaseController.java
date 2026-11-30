package io.ontology.cases.api;

import io.ontology.cases.cases.CaseRecord;
import io.ontology.cases.cases.CaseService;
import io.ontology.cases.workflow.WorkflowService;
import io.ontology.cases.workflow.WorkflowService.TaskView;
import io.ontology.cases.workflow.WorkflowService.WorkflowView;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import org.springframework.http.HttpStatus;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api")
public class CaseController {

    public record NewCase(@NotBlank @Size(min = 2, max = 200) String name, @Size(max = 2000) String description,
                          @NotBlank @Size(min = 2, max = 200) String legalBasisRef) {
    }

    public record Decision(@NotBlank String outcome, @Size(max = 2000) String reason) {
    }

    public record Event(@NotBlank String type) {
    }

    private final CaseService cases;
    private final WorkflowService workflow;

    public CaseController(CaseService cases, WorkflowService workflow) {
        this.cases = cases;
        this.workflow = workflow;
    }

    @GetMapping("/cases")
    public List<CaseRecord> list() {
        return cases.list();
    }

    @PostMapping("/cases")
    @ResponseStatus(HttpStatus.CREATED)
    @PreAuthorize("hasAnyRole('CASE_MANAGER', 'ADMIN')")
    public CaseRecord create(@Valid @RequestBody NewCase body, Authentication auth) {
        return cases.create(body.name(), body.description(), body.legalBasisRef(), auth.getName());
    }

    @GetMapping("/cases/{id}")
    public CaseRecord get(@PathVariable UUID id) {
        return cases.get(id);
    }

    @GetMapping("/cases/{id}/workflow")
    public WorkflowView workflow(@PathVariable UUID id, Authentication auth) {
        return workflow.view(id, Caller.of(auth).roles());
    }

    @PostMapping("/cases/{id}/tasks/{taskId}/complete")
    public WorkflowView complete(@PathVariable UUID id, @PathVariable String taskId,
                                 @Valid @RequestBody Decision body, Authentication auth) {
        Caller caller = Caller.of(auth);
        workflow.complete(id, taskId, body.outcome(), body.reason(), caller.username(), caller.roles());
        return workflow.view(id, caller.roles());
    }

    /** Called by pipeline-api with a SYSTEM token: SOURCE_STARTED or INGESTION_COMPLETED. */
    @PostMapping("/cases/{id}/events")
    @PreAuthorize("hasRole('SYSTEM')")
    public Map<String, Boolean> event(@PathVariable UUID id, @Valid @RequestBody Event body) {
        return Map.of("accepted", workflow.signal(id, body.type()));
    }

    @GetMapping("/tasks")
    public List<TaskView> myTasks(Authentication auth) {
        return workflow.myTasks(Caller.of(auth).roles());
    }
}

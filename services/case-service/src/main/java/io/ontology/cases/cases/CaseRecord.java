package io.ontology.cases.cases;

import java.time.OffsetDateTime;
import java.util.UUID;

public record CaseRecord(UUID id, String name, String description, String legalBasisRef, String status,
                         String createdBy, OffsetDateTime createdAt, OffsetDateTime updatedAt,
                         long messages, long entities) {
}

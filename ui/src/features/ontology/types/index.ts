export interface OntologyClass {
  id: string; label: string; color: string; level: number; description: string; key: string; kinds: string[]; count: number;
}
export interface OntologyRelation { id: string; source: string; target: string; description: string; count: number }
export interface Ontology {
  name: string; version: number; classes: OntologyClass[]; relations: OntologyRelation[]; entity_kinds: Record<string, number>;
}

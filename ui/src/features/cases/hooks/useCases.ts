import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { casesApi } from "../services/casesApi";

export const useCases = () => useQuery({ queryKey: ["cases"], queryFn: casesApi.list });
export const useCase = (id: string) => useQuery({ queryKey: ["case", id], queryFn: () => casesApi.get(id) });

export function useCreateCase() {
  const qc = useQueryClient();
  return useMutation({ mutationFn: casesApi.create, onSuccess: () => qc.invalidateQueries({ queryKey: ["cases"] }) });
}

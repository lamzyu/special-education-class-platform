import { client, unwrap } from "../client";
import type { components } from "../generated/schema";

type Schema = components["schemas"];
export type MaterialSet = Schema["MaterialSet"];
export type Material = Schema["classroom_contracts__student_materials__Material"];

export const studentMaterialsApi = {
  list: async () => unwrap(await client.GET("/api/v1/student-materials")).items,
  forLesson: async (id: string) =>
    unwrap(await client.GET("/api/v1/lessons/{id}/student-materials", {
      params: { path: { id } },
    })).items[0] ?? null,
  get: async (material_id: string) =>
    unwrap(await client.GET("/api/v1/student-materials/{material_id}", {
      params: { path: { material_id } },
    })),
  delete: async (material_id: string) =>
    unwrap(await client.DELETE("/api/v1/student-materials/{material_id}", {
      params: { path: { material_id } },
    })),
  save: async (material_id: string, expected_revision: number, materials: Material[]) =>
    unwrap(await client.PUT("/api/v1/student-materials/{material_id}", {
      params: { path: { material_id } }, body: { expected_revision, materials },
    })),
};

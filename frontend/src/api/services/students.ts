import { client, unwrap } from "../client";
import type { components } from "../generated/schema";

type Schema = components["schemas"];

export type Student = Schema["Student"];
export type StudentInput = Schema["StudentCreate"];
export type AbcRecord = Schema["AbcRecord"];
export type AbcRecordInput = Schema["AbcRecordInput"];
export type GrowthEntry = Schema["GrowthEntry"];
export type GrowthEntryInput = Schema["GrowthEntryInput"];

export const studentsApi = {
  list: async () => unwrap(await client.GET("/api/v1/students")),
  create: async (body: StudentInput) =>
    unwrap(await client.POST("/api/v1/students", { body })),
  update: async (id: string, body: Schema["StudentPatch"]) =>
    unwrap(
      await client.PATCH("/api/v1/students/{id}", {
        params: { path: { id } },
        body,
      }),
    ),

};

export const profileApi = {
  abcRecords: async (id: string) =>
    unwrap(
      await client.GET("/api/v1/students/{id}/abc-records", {
        params: { path: { id } },
      }),
    ).items,
  addAbcRecord: async (id: string, body: AbcRecordInput) =>
    unwrap(
      await client.POST("/api/v1/students/{id}/abc-records", {
        params: { path: { id } },
        body,
      }),
    ),
  updateAbcRecord: async (id: string, recordId: string, body: AbcRecordInput) =>
    unwrap(await client.PUT("/api/v1/students/{id}/abc-records/{record_id}", {
      params: { path: { id, record_id: recordId } }, body,
    })),
  deleteAbcRecord: async (id: string, recordId: string) =>
    unwrap(await client.DELETE("/api/v1/students/{id}/abc-records/{record_id}", {
      params: { path: { id, record_id: recordId } },
    })),
  growthEntries: async (id: string) =>
    unwrap(
      await client.GET("/api/v1/students/{id}/growth-entries", {
        params: { path: { id } },
      }),
    ).items,
  addGrowthEntry: async (id: string, body: GrowthEntryInput) =>
    unwrap(
      await client.POST("/api/v1/students/{id}/growth-entries", {
        params: { path: { id } },
        body,
      }),
    ),
  updateGrowthEntry: async (id: string, entryId: string, body: GrowthEntryInput) =>
    unwrap(await client.PUT("/api/v1/students/{id}/growth-entries/{entry_id}", {
      params: { path: { id, entry_id: entryId } }, body,
    })),
  deleteGrowthEntry: async (id: string, entryId: string) =>
    unwrap(await client.DELETE("/api/v1/students/{id}/growth-entries/{entry_id}", {
      params: { path: { id, entry_id: entryId } },
    })),


};

import { client, unwrap } from "../client";
import type { components } from "../generated/schema";

type Schema = components["schemas"];
export type PreparationSession = Schema["PreparationSession"];
export type PreparationInputs = Schema["PreparationInputs"];
export type PreparationBrief = Schema["PreparationBrief"];
export type PreparationDomain = PreparationSession["domain"];
export type PreparationInteractionInput = Schema["PreparationInteractionInput"];

export const preparationApi = {
  saveDraft: async (session_id: string, expected_revision: number, draft: Schema["PreparationDraft"]) =>
    unwrap(await client.PUT("/api/v1/preparation/{session_id}/draft", {
      params: { path: { session_id } }, body: { expected_revision, draft },
    })),
  restart: async (session_id: string) =>
    unwrap(await client.POST("/api/v1/preparation/{session_id}/restart", {
      params: { path: { session_id } },
    })),
  open: async (id: string, domain: PreparationDomain) =>
    unwrap(await client.PUT("/api/v1/lessons/{id}/preparation/{domain}", {
      params: { path: { id, domain } },
    })),
  get: async (session_id: string) =>
    unwrap(await client.GET("/api/v1/preparation/{session_id}", {
      params: { path: { session_id } },
    })),
  update: async (session_id: string, expected_revision: number, inputs: PreparationInputs) =>
    unwrap(await client.PATCH("/api/v1/preparation/{session_id}", {
      params: { path: { session_id } }, body: { expected_revision, inputs },
    })),
  interact: async (session_id: string, body: Schema["PreparationInteractionInput"]) =>
    unwrap(await client.POST("/api/v1/preparation/{session_id}/interactions", {
      params: { path: { session_id } }, body,
    })),
  retry: async (session_id: string, interaction_id: string, expected_revision: number) =>
    unwrap(await client.POST("/api/v1/preparation/{session_id}/interactions/{interaction_id}/retry", {
      params: { path: { session_id, interaction_id } }, body: { expected_revision },
    })),
  confirm: async (session_id: string, expected_revision: number, brief: PreparationBrief) =>
    unwrap(await client.PUT("/api/v1/preparation/{session_id}/brief", {
      params: { path: { session_id } }, body: { expected_revision, brief },
    })),
};

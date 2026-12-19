import { currentUser } from "./session";

function key(scope: string) {
  const userId = currentUser.value?.id;
  return userId ? `classroom:${userId}:${scope}` : null;
}

export function readDraft<T>(scope: string): T | null {
  const name = key(scope);
  if (!name) return null;
  try {
    return JSON.parse(localStorage.getItem(name) || "null") as T | null;
  } catch {
    return null;
  }
}

export function tryWriteDraft(scope: string, value: unknown): boolean {
  const name = key(scope);
  if (!name) return false;
  try {
    localStorage.setItem(name, JSON.stringify(value));
    return true;
  } catch {
    return false;
  }
}

export function writeDraft(scope: string, value: unknown) {
  tryWriteDraft(scope, value);
}

export function tryClearDraft(scope: string): boolean {
  const name = key(scope);
  if (!name) return false;
  try {
    localStorage.removeItem(name);
    return true;
  } catch {
    return false;
  }
}

export function clearDraft(scope: string) {
  tryClearDraft(scope);
}

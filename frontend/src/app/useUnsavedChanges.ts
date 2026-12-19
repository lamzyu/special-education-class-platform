import { onMounted, onUnmounted, type Ref } from "vue";
import { onBeforeRouteLeave } from "vue-router";
import { ElMessageBox } from "element-plus";

export async function askDraftChoice(label: string): Promise<"save" | "discard" | "cancel"> {
  try {
    await ElMessageBox.confirm(`${label}有未保存的修改，是否保存？关闭弹窗可继续编辑。`, "未保存的修改", {
      confirmButtonText: "保存", cancelButtonText: "不保存", distinguishCancelAndClose: true,
    });
    return "save";
  } catch (choice) {
    return choice === "cancel" ? "discard" : "cancel";
  }
}

export function useUnsavedChanges(dirty: Ref<boolean>, handleExit: () => Promise<boolean>) {
  const beforeUnload = (event: BeforeUnloadEvent) => {
    if (dirty.value) { event.preventDefault(); event.returnValue = ""; }
  };
  onMounted(() => window.addEventListener("beforeunload", beforeUnload));
  onUnmounted(() => window.removeEventListener("beforeunload", beforeUnload));
  onBeforeRouteLeave(() => dirty.value ? handleExit() : true);
}

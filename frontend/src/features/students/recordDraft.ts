import { ElMessageBox } from "element-plus";

export async function confirmRecordExit(dirty: boolean, save: () => Promise<boolean>): Promise<boolean> {
  if (!dirty) return true;
  try {
    await ElMessageBox.confirm("记录有未保存的修改，是否保存？", "保存记录", {
      confirmButtonText: "保存",
      cancelButtonText: "不保存",
      distinguishCancelAndClose: true,
    });
    return await save();
  } catch (choice) {
    return choice === "cancel";
  }
}

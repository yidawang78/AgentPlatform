import { Button } from "@/components/bs-ui/button";
import { Dialog, DialogContent, DialogFooter, DialogHeader, DialogTitle } from "@/components/bs-ui/dialog";
import { Input, Textarea } from "@/components/bs-ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/bs-ui/select";
import { skillToolApi } from "@/controllers/API/skillTool";
import { captureAndAlertRequestErrorHoc } from "@/controllers/request";
import { forwardRef, useEffect, useImperativeHandle, useState } from "react";

const emptyForm = {
  name: "",
  description: "",
  source_app_id: "",
  source_app_type: "workflow" as "workflow" | "assistant",
  input_schema: "{}",
  enabled: true,
};

const EditSkillTool = forwardRef(function EditSkillTool({ onReload }: { onReload: () => void }, ref) {
  const [open, setOpen] = useState(false);
  const [sources, setSources] = useState<any[]>([]);
  const [form, setForm] = useState(emptyForm);

  useImperativeHandle(ref, () => ({
    open() {
      setForm(emptyForm);
      setOpen(true);
    },
  }));

  useEffect(() => {
    if (!open) return;
    skillToolApi.sources().then(setSources);
  }, [open]);

  const submit = async () => {
    let inputSchema = {};
    try {
      inputSchema = form.input_schema ? JSON.parse(form.input_schema) : {};
    } catch {
      inputSchema = {};
    }
    const res = await captureAndAlertRequestErrorHoc(skillToolApi.create({
      name: form.name,
      description: form.description,
      source_app_id: form.source_app_id,
      source_app_type: form.source_app_type,
      input_schema: inputSchema,
      enabled: form.enabled,
    }));
    if (res) {
      setOpen(false);
      onReload();
    }
  };

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogContent className="sm:max-w-[625px] bg-background-login">
        <DialogHeader>
          <DialogTitle>创建 Skill 工具</DialogTitle>
        </DialogHeader>
        <div className="space-y-4">
          <div>
            <label className="bisheng-label">工具名称</label>
            <Input className="mt-2" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
          </div>
          <div>
            <label className="bisheng-label">来源应用</label>
            <Select value={form.source_app_id} onValueChange={(value) => {
              const source = sources.find((item) => item.id === value);
              setForm({
                ...form,
                source_app_id: value,
                source_app_type: source?.flow_type === 5 ? "assistant" : "workflow",
                name: form.name || `${source?.name || ""} Tool`,
                description: form.description || source?.description || "",
              });
            }}>
              <SelectTrigger className="mt-2">
                <SelectValue placeholder="选择工作流或助手" />
              </SelectTrigger>
              <SelectContent>
                {sources.map((source) => (
                  <SelectItem key={source.id} value={source.id}>
                    {source.name} · {source.flow_type === 5 ? "助手" : "工作流"}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          <div>
            <label className="bisheng-label">描述</label>
            <Textarea className="mt-2" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
          </div>
          <div>
            <label className="bisheng-label">输入 Schema(JSON)</label>
            <Textarea className="mt-2 font-mono" value={form.input_schema} onChange={(e) => setForm({ ...form, input_schema: e.target.value })} />
          </div>
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={() => setOpen(false)}>取消</Button>
          <Button disabled={!form.name || !form.source_app_id} onClick={submit}>创建</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
});

export default EditSkillTool;

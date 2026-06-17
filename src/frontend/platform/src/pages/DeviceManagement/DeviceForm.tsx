import { useTranslation } from "react-i18next";
import { Input } from "@/components/bs-ui/input";
import { Button } from "@/components/bs-ui/button";

export default function DeviceForm() {
  const { t } = useTranslation();

  return (
    <div className="p-6 max-w-xl">
      <h3 className="text-lg font-medium mb-4">{t('device.form.title') ?? '新增设备'}</h3>
      <div className="space-y-4">
        <Input placeholder={t('device.form.name') ?? '设备名称'} />
        <Input placeholder={t('device.form.ip') ?? 'IP 地址'} />
        <div className="flex gap-2">
          <Button>{t('cancel') ?? '取消'}</Button>
          <Button>{t('save') ?? '保存'}</Button>
        </div>
      </div>
    </div>
  )
}

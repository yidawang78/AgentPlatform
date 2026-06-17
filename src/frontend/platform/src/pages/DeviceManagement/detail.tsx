import { useParams, useNavigate } from "react-router-dom";
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { getDeviceById } from "./mockData";
import { Button } from "@/components/bs-ui/button";

export default function DeviceDetailPage() {
  const { t } = useTranslation();
  const { id } = useParams();
  const navigate = useNavigate();
  const [device, setDevice] = useState<any>(null);

  useEffect(() => {
    if (id) {
      setDevice(getDeviceById(id));
    }
  }, [id]);

  if (!device) return <div className="p-6">{t('device.notFound') ?? '设备未找到'}</div>

  return (
    <div className="p-6">
      <div className="mb-4">
        <Button variant="outline" onClick={() => navigate(-1)}>{t('back') ?? '返回'}</Button>
      </div>
      <div className="bg-white dark:bg-[#0b0b0b] rounded p-6">
        <h2 className="text-lg font-medium mb-2">{device.name}</h2>
        <div className="text-sm text-gray-700 dark:text-gray-200">ID: {device.id}</div>
        <div className="text-sm text-gray-700 dark:text-gray-200">类型: {device.type}</div>
        <div className="text-sm text-gray-700 dark:text-gray-200">IP: {device.ip}</div>
        <div className="text-sm text-gray-700 dark:text-gray-200">在线: {device.online ? (t('device.online') ?? '在线') : (t('device.offline') ?? '离线')}</div>
        <div className="text-sm text-gray-700 dark:text-gray-200 mt-2">备注: {device.remark}</div>
        <div className="text-sm text-gray-700 dark:text-gray-200 mt-2">最近上报: {device.last_seen}</div>
      </div>
    </div>
  )
}

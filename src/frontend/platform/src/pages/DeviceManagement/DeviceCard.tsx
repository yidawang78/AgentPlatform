import { Button } from "@/components/bs-ui/button";
import { useTranslation } from "react-i18next";
import { Device } from "./mockData";

interface Props {
  device: Device;
  onToggle: (id: string) => void;
  onView: (id: string) => void;
}

export default function DeviceCard({ device, onToggle, onView }: Props) {
  const { t } = useTranslation();
  const statusClass = device.online ? 'text-green-500' : 'text-gray-600';

  const baseUrl = (__APP_ENV__?.BASE_URL) ?? (window as any).__APP_ENV__?.BASE_URL ?? '';

  const bgMap = {
    camera: `${baseUrl}/assets/fnl/device-bg-camera.svg`,
    switch: `${baseUrl}/assets/fnl/device-bg-switch.svg`,
    sensor: `${baseUrl}/assets/fnl/device-bg-sensor.svg`
  } as const;

  const bgUrl = bgMap[device.type] || `${baseUrl}/assets/fnl/device-bg.svg`;

  return (
    <div className="bg-white dark:bg-[#0b0b0b] rounded-lg shadow p-4 flex flex-col justify-between" style={{
      backgroundImage: `url(${bgUrl})`,
      backgroundPosition: 'right bottom',
      backgroundSize: '40%',
      backgroundRepeat: 'no-repeat'
    }}>
      <div>
        <div className="flex items-center justify-between">
          <div>
            <div className="font-medium text-base">{device.name}</div>
            <div className="text-xs text-muted mt-1">{device.type} · {device.ip}</div>
          </div>
          <div className={`text-sm ${statusClass} font-medium`}>{device.online ? t('device.online') ?? '在线' : t('device.offline') ?? '离线'}</div>
        </div>
            <div className="text-sm text-gray-700 dark:text-gray-200 mt-3">{device.remark}</div>
      </div>
      <div className="flex gap-2 mt-4">
        <Button variant="outline" size="sm" onClick={() => onView(device.id)}>{t('device.view') ?? '查看'}</Button>
        <Button size="sm" onClick={() => onToggle(device.id)}>{device.online ? (t('device.action.off') ?? '下线') : (t('device.action.on') ?? '上线')}</Button>
      </div>
    </div>
  );
}

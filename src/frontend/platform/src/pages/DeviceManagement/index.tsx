import { useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { Input } from "@/components/bs-ui/input";
import { Select } from "@/components/bs-ui/select";
import DeviceCard from "./DeviceCard";
import { sampleDevices, Device } from "./mockData";

export default function DeviceList() {
  const { t } = useTranslation();
  const [keyword, setKeyword] = useState('');
  const [typeFilter, setTypeFilter] = useState('all');
  const [devices, setDevices] = useState<Device[]>(sampleDevices.slice());
  const navigate = useNavigate();

  const filtered = useMemo(() => {
    return devices.filter(d => {
      if (typeFilter !== 'all' && d.type !== typeFilter) return false;
      if (!keyword) return true;
      return d.name.includes(keyword) || d.ip?.includes(keyword) || d.id.includes(keyword);
    })
  }, [devices, keyword, typeFilter]);

  const onToggle = (id: string) => {
    setDevices(prev => prev.map(d => d.id === id ? { ...d, online: !d.online } : d));
  }

  const onView = (id: string) => {
    navigate(`/devices/${id}`);
  }

  return (
    <div className="p-6">
      <div className="flex justify-between items-center mb-6">
        <div className="flex gap-3">
          <Input placeholder={t('device.search') ?? '搜索设备'} value={keyword} onChange={(e) => setKeyword(e.target.value)} />
          <select value={typeFilter} onChange={(e) => setTypeFilter(e.target.value)} className="w-40 border rounded px-2 py-1">
            <option value="all">{t('device.filter.all') ?? '全部类型'}</option>
            <option value="camera">{t('device.type.camera') ?? '摄像头'}</option>
            <option value="switch">{t('device.type.switch') ?? '开关'}</option>
            <option value="sensor">{t('device.type.sensor') ?? '传感器'}</option>
          </select>
        </div>
      </div>

      <div className="grid grid-cols-3 gap-4">
        {filtered.map(dev => (
          <DeviceCard key={dev.id} device={dev} onToggle={onToggle} onView={onView} />
        ))}
      </div>
    </div>
  )
}

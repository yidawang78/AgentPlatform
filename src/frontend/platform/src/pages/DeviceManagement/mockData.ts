export type DeviceType = 'camera' | 'switch' | 'sensor';

export interface Device {
  id: string;
  name: string;
  type: DeviceType;
  online: boolean;
  ip?: string;
  remark?: string;
  last_seen?: string;
}

export const sampleDevices: Device[] = [
  {
    id: 'dev-001',
    name: '门口摄像头 001',
    type: 'camera',
    online: true,
    ip: '192.168.1.21',
    last_seen: new Date().toISOString(),
    remark: '分辨率 1080p'
  },
  {
    id: 'dev-002',
    name: '会议室灯控 002',
    type: 'switch',
    online: true,
    ip: '192.168.1.22',
    last_seen: new Date().toISOString(),
    remark: '可远程开关'
  },
  {
    id: 'dev-003',
    name: '库房温湿度 003',
    type: 'sensor',
    online: false,
    ip: '192.168.1.23',
    last_seen: new Date(Date.now() - 1000 * 60 * 60).toISOString(),
    remark: '温度 26℃ 湿度 48%'
  },
  {
    id: 'dev-004',
    name: '健身镜 004',
    type: 'camera',
    online: true,
    ip: '192.168.1.24',
    last_seen: new Date().toISOString(),
    remark: '支持摄像与教练同步'
  },
  {
    id: 'dev-005',
    name: '窗帘 005',
    type: 'switch',
    online: true,
    ip: '192.168.1.25',
    last_seen: new Date().toISOString(),
    remark: '电动窗帘，支持定时'
  },
  {
    id: 'dev-006',
    name: '电视 006',
    type: 'switch',
    online: false,
    ip: '192.168.1.26',
    last_seen: new Date(Date.now() - 1000 * 60 * 30).toISOString(),
    remark: '支持投屏'
  },
  {
    id: 'dev-007',
    name: '台灯 007',
    type: 'switch',
    online: true,
    ip: '192.168.1.27',
    last_seen: new Date().toISOString(),
    remark: '颜色可调节'
  }
];

export const getDeviceById = (id: string) => sampleDevices.find(d => d.id === id) || null;

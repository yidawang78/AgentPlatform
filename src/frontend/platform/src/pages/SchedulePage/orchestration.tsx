import { useState } from 'react';
import { Search, Plus, Edit2, Trash2 } from 'lucide-react';
import { NavLink } from 'react-router-dom';
import OrchestrationModal from './components/OrchestrationModal';

const mockTasks = Array.from({ length: 8 }, (_, i) => ({
    id: 132111444 + i,
    name: `account12-${i}`,
    creator: 'John MK',
    createTime: '2025-12-11',
    status: i % 3 === 0 ? 'Active' : 'Inactive',
    updateTime: '2025-12-12',
}));

export default function OrchestrationPage() {
    const [search, setSearch] = useState('');
    const [tasks, setTasks] = useState(mockTasks);
    const [showNew, setShowNew] = useState(false);

    const filtered = tasks.filter(t =>
        t.name.includes(search) || String(t.id).includes(search)
    );

    const handleCreate = (data: any) => {
        // for demo push a new task
        const newTask = {
            id: Date.now(),
            name: data.template || 'new-task',
            creator: 'You',
            createTime: new Date().toISOString().slice(0, 10),
            status: data.draft ? 'Draft' : 'Active',
            updateTime: new Date().toISOString().slice(0, 10),
        };
        setTasks((t) => [newTask, ...t]);
    }

    return (
        <div className="h-full w-full p-6 overflow-auto bg-[#f5f7fa]">


            <div className="grid grid-cols-1 gap-4">
                <div className="grid grid-cols-3 gap-4 mb-6">
                    <Card title="MEC集群健康度" value="正常 (在线节点: 612)" />
                    <Card title="智能城域网状态" value="连接稳定/设备在线率: 98%" />
                    <Card title="今日下发任务" value="成功: 5 失败: 2 进行中: 3" />
                </div>

                <div className="bg-white rounded-xl p-4 shadow-sm">
                    <div className="flex justify-between items-center mb-3">
                        <div className="flex items-center gap-2">
                            <Search className="w-4 h-4 text-gray-400" />
                            <input
                                className="pl-2 pr-3 py-1 border rounded-lg text-sm"
                                placeholder="任务名称/任务ID 搜索"
                                value={search}
                                onChange={(e) => setSearch(e.target.value)}
                            />
                        </div>
                        <div className="flex items-center gap-2">
                            <select className="px-2 py-1 border rounded-lg text-sm">
                                <option>全部状态</option>
                                <option>Active</option>
                                <option>Inactive</option>
                                <option>Draft</option>
                            </select>
                            <button className="flex items-center gap-2 px-3 py-1 bg-orange-600 text-white rounded-lg text-sm" onClick={() => setShowNew(true)}>
                                <Plus className="w-4 h-4" /> 新建
                            </button>
                        </div>
                    </div>

                    <table className="w-full">
                        <thead>
                            <tr className="text-left text-xs font-semibold text-gray-500 uppercase tracking-wider border-b">
                                <th className="px-3 py-2"><input type="checkbox" /></th>
                                <th className="px-3 py-2">任务ID</th>
                                <th className="px-3 py-2">业务名称</th>
                                <th className="px-3 py-2">创建人</th>
                                <th className="px-3 py-2">创建时间</th>
                                <th className="px-3 py-2">状态</th>
                                <th className="px-3 py-2">最近更新时间</th>
                                <th className="px-3 py-2">操作</th>
                            </tr>
                        </thead>
                        <tbody>
                            {filtered.map((t, idx) => (
                                <tr key={t.id} className="border-b last:border-b-0 hover:bg-gray-50 text-sm">
                                    <td className="px-3 py-3"><input type="checkbox" /></td>
                                    <td className="px-3 py-3">{t.id}</td>
                                    <td className="px-3 py-3">{t.name}</td>
                                    <td className="px-3 py-3">{t.creator}</td>
                                    <td className="px-3 py-3">{t.createTime}</td>
                                    <td className="px-3 py-3">
                                        <span className={`px-2 py-1 rounded-full text-xs font-medium ${t.status === 'Active' ? 'bg-green-50 text-green-600' : t.status === 'Draft' ? 'bg-yellow-50 text-yellow-600' : 'bg-red-50 text-red-600'}`}>
                                            {t.status}
                                        </span>
                                    </td>
                                    <td className="px-3 py-3">{t.updateTime}</td>
                                    <td className="px-3 py-3">
                                        <button className="text-orange-600 mr-3"><Edit2 className="inline-block w-4 h-4" /></button>
                                        <button className="text-red-600"><Trash2 className="inline-block w-4 h-4" /></button>
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>

                    <div className="mt-4 text-right text-sm text-gray-500">共 {filtered.length} 项 &nbsp; 第 1 页</div>
                </div>
            </div>

            <OrchestrationModal visible={showNew} onClose={() => setShowNew(false)} onSubmit={(d) => { handleCreate(d); }} />
        </div>
    );
}

function Card({ title, value }: { title: string; value: string }) {
    return (
        <div className="bg-white rounded-xl p-4 shadow-sm">
            <p className="text-sm text-gray-500">{title}</p>
            <p className="text-lg font-semibold text-gray-900 mt-2">{value}</p>
        </div>
    );
}

function StepBox({ step, title, active = false }: { step: number; title: string; active?: boolean }) {
    return (
        <div className={`px-3 py-2 rounded-md text-sm ${active ? 'bg-orange-50 text-orange-700' : 'bg-gray-100 text-gray-600'}`}>
            <div className="font-medium">步骤 {step}</div>
            <div className="mt-1 text-xs">{title}</div>
        </div>
    );
}

import { useState } from 'react';
import { X, ChevronLeft, ChevronRight } from 'lucide-react';

export default function OrchestrationModal({ visible, onClose, onSubmit }: { visible: boolean; onClose: () => void; onSubmit: (data: any) => void }) {
    const [step, setStep] = useState(1);
    const [form, setForm] = useState<any>({
        mecNode: '',
        template: '',
        resources: '',
        network: '',
        srcDst: '',
        routePolicy: '',
        path: '',
        qos: '',
        bandwidth: '',
        terminal: '',
        pushConfig: '',
    });

    if (!visible) return null;

    const next = () => setStep((s) => Math.min(5, s + 1));
    const prev = () => setStep((s) => Math.max(1, s - 1));

    const update = (key: string, value: any) => setForm((f: any) => ({ ...f, [key]: value }));

    return (
        <div className="fixed inset-0 z-50 flex items-start justify-center pt-20">
            <div className="absolute inset-0 bg-black/40" onClick={onClose} />
            <div className="relative bg-white w-[920px] rounded-xl shadow-lg p-6 z-10">
                <div className="flex justify-between items-center mb-4">
                    <h3 className="text-lg font-semibold">业务创建向导</h3>
                    <button className="p-2 rounded hover:bg-gray-100" onClick={onClose}><X className="w-4 h-4" /></button>
                </div>

                {/* Steps */}
                <div className="mb-6">
                    <div className="flex items-center justify-between text-sm text-gray-500 mb-3">
                        <div className={`flex-1 text-center ${step === 1 ? 'text-orange-600 font-medium' : ''}`}>步骤1：基础信息</div>
                        <div className={`flex-1 text-center ${step === 2 ? 'text-orange-600 font-medium' : ''}`}>步骤2：MEC边缘云配置</div>
                        <div className={`flex-1 text-center ${step === 3 ? 'text-orange-600 font-medium' : ''}`}>步骤3：智能城域网配置</div>
                        <div className={`flex-1 text-center ${step === 4 ? 'text-orange-600 font-medium' : ''}`}>步骤4：终端配置</div>
                        <div className={`flex-1 text-center ${step === 5 ? 'text-orange-600 font-medium' : ''}`}>步骤5：校验与确认</div>
                    </div>
                    <div className="h-2 bg-gray-100 rounded-full overflow-hidden">
                        <div className="h-full bg-orange-600 rounded-full" style={{ width: `${(step - 1) * 25}%` }} />
                    </div>
                </div>

                <div className="space-y-4">
                    {step === 1 && (
                        <div>
                            <div className="mb-3">
                                <label className="text-sm text-gray-600">选择MEC节点</label>
                                <input className="mt-1 w-full border rounded px-3 py-2" value={form.mecNode} onChange={e => update('mecNode', e.target.value)} placeholder="选择MEC节点" />
                            </div>
                            <div className="mb-3">
                                <label className="text-sm text-gray-600">业务模板选择</label>
                                <input className="mt-1 w-full border rounded px-3 py-2" value={form.template} onChange={e => update('template', e.target.value)} placeholder="业务模板选择" />
                            </div>
                            <div className="mb-3">
                                <label className="text-sm text-gray-600">资源申请</label>
                                <textarea className="mt-1 w-full border rounded px-3 py-2" rows={3} value={form.resources} onChange={e => update('resources', e.target.value)} placeholder="资源申请" />
                            </div>
                            <div>
                                <label className="text-sm text-gray-600">网络配置</label>
                                <textarea className="mt-1 w-full border rounded px-3 py-2" rows={2} value={form.network} onChange={e => update('network', e.target.value)} placeholder="网络配置" />
                            </div>
                        </div>
                    )}

                    {step === 2 && (
                        <div>
                            <div className="mb-3">
                                <label className="text-sm text-gray-600">源/目的配置</label>
                                <input className="mt-1 w-full border rounded px-3 py-2" value={form.srcDst} onChange={e => update('srcDst', e.target.value)} placeholder="源/目的配置" />
                            </div>
                            <div className="mb-3">
                                <label className="text-sm text-gray-600">路由策略</label>
                                <input className="mt-1 w-full border rounded px-3 py-2" value={form.routePolicy} onChange={e => update('routePolicy', e.target.value)} placeholder="路由策略" />
                            </div>
                            <div className="mb-3">
                                <label className="text-sm text-gray-600">路径选择</label>
                                <input className="mt-1 w-full border rounded px-3 py-2" value={form.path} onChange={e => update('path', e.target.value)} placeholder="路径选择" />
                            </div>
                            <div className="mb-3">
                                <label className="text-sm text-gray-600">QoS策略</label>
                                <input className="mt-1 w-full border rounded px-3 py-2" value={form.qos} onChange={e => update('qos', e.target.value)} placeholder="QoS策略" />
                            </div>
                            <div>
                                <label className="text-sm text-gray-600">带宽要求</label>
                                <input className="mt-1 w-full border rounded px-3 py-2" value={form.bandwidth} onChange={e => update('bandwidth', e.target.value)} placeholder="带宽要求" />
                            </div>
                        </div>
                    )}

                    {step === 3 && (
                        <div>
                            <div className="mb-3">
                                <label className="text-sm text-gray-600">智能城域网策略</label>
                                <input className="mt-1 w-full border rounded px-3 py-2" placeholder="智能城域网策略" />
                            </div>
                            <div className="mb-3">
                                <label className="text-sm text-gray-600">路由选择</label>
                                <input className="mt-1 w-full border rounded px-3 py-2" placeholder="路由选择" />
                            </div>
                            <div>
                                <label className="text-sm text-gray-600">QoS配置</label>
                                <input className="mt-1 w-full border rounded px-3 py-2" placeholder="QoS配置" />
                            </div>
                        </div>
                    )}

                    {step === 4 && (
                        <div>
                            <div className="mb-3">
                                <label className="text-sm text-gray-600">终端节点选择</label>
                                <input className="mt-1 w-full border rounded px-3 py-2" value={form.terminal} onChange={e => update('terminal', e.target.value)} placeholder="终端节点选择" />
                            </div>
                            <div>
                                <label className="text-sm text-gray-600">配置下发</label>
                                <textarea className="mt-1 w-full border rounded px-3 py-2" rows={3} value={form.pushConfig} onChange={e => update('pushConfig', e.target.value)} placeholder="配置下发" />
                            </div>
                        </div>
                    )}

                    {step === 5 && (
                        <div>
                            <div className="mb-4">
                                <label className="text-sm text-gray-600">配置预览</label>
                                <pre className="mt-2 p-3 bg-gray-50 rounded text-sm overflow-auto max-h-40">{JSON.stringify(form, null, 2)}</pre>
                            </div>
                            <div className="mb-3">
                                <label className="text-sm text-gray-600">一键校验</label>
                                <div className="mt-2">
                                    <button className="px-4 py-2 bg-orange-600 text-white rounded">开始校验</button>
                                </div>
                            </div>
                        </div>
                    )}
                </div>

                <div className="flex justify-between items-center mt-6">
                    <div>
                        {step > 1 && (
                            <button className="flex items-center gap-2 px-3 py-2 border rounded" onClick={prev}><ChevronLeft className="w-4 h-4" /> 上一步</button>
                        )}
                    </div>
                    <div className="flex items-center gap-3">
                        {step < 5 && (
                            <button className="px-5 py-2 bg-orange-600 text-white rounded" onClick={next}>下一步</button>
                        )}

                        {step === 5 && (
                            <>
                                <button className="px-4 py-2 border rounded" onClick={() => { onSubmit({ ...form, draft: true }); onClose(); }}>保存为草稿</button>
                                <button className="px-4 py-2 bg-orange-600 text-white rounded" onClick={() => { onSubmit({ ...form, draft: false }); onClose(); }}>立即下发</button>
                            </>
                        )}
                    </div>
                </div>

            </div>
        </div>
    );
}

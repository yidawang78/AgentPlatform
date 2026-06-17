export const normalizeCreateAppFormValue = (value: unknown): string => {
    if (value === null || value === undefined) return '';
    return String(value);
};

const hasWorkflowData = (data: any) => (
    data
    && typeof data === 'object'
    && Array.isArray(data.nodes)
    && Array.isArray(data.edges)
);

export const getCreateAppTemplateFlowData = (template: any) => {
    if (hasWorkflowData(template?.data)) return template.data;
    if (hasWorkflowData(template?.data?.data)) return template.data.data;
    return template?.data;
};

export const getCreateAppTemplateNodes = (template: any): any[] => {
    const nodes = getCreateAppTemplateFlowData(template)?.nodes;
    return Array.isArray(nodes) ? nodes : [];
};

export const normalizeCreateAppTemplatePayload = (template: any) => {
    const flowData = getCreateAppTemplateFlowData(template);
    if (flowData === template?.data) return template;
    return {
        ...template,
        data: flowData,
    };
};

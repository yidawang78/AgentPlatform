const mockMutationConfigs: any[] = [];
const mockQueryData = new Map<string, any>();

const keyOf = (key: unknown) => JSON.stringify(key);

const mockQueryClient = {
  removeQueries: jest.fn(),
  getQueryData: jest.fn((key: unknown) => mockQueryData.get(keyOf(key))),
  setQueryData: jest.fn((key: unknown, valueOrUpdater: unknown) => {
    const previous = mockQueryData.get(keyOf(key));
    const next =
      typeof valueOrUpdater === 'function'
        ? (valueOrUpdater as (value: unknown) => unknown)(previous)
        : valueOrUpdater;
    mockQueryData.set(keyOf(key), next);
    return next;
  }),
};

const normalizeMutationConfig = (args: unknown[]) => {
  if (typeof args[0] === 'function') {
    return { mutationFn: args[0], ...((args[1] as object | undefined) ?? {}) };
  }
  if (Array.isArray(args[0])) {
    return { mutationKey: args[0], ...((args[1] as object | undefined) ?? {}) };
  }
  return args[0];
};

const mockUseMutation = jest.fn((...args: unknown[]) => {
  const config = normalizeMutationConfig(args);
  mockMutationConfigs.push(config);
  return config;
});

jest.mock('@tanstack/react-query', () => ({
  useMutation: (...args: unknown[]) => mockUseMutation(...args),
  useQueryClient: () => mockQueryClient,
}));

import * as agentMutations from './mutations';
import { dataService, defaultOrderQuery, QueryKeys } from '~/data-provider/data-provider/src';

const mockService = (name: keyof typeof dataService, value: unknown) =>
  jest.spyOn(dataService, name as never).mockResolvedValue(value as never);

const seedQuery = (key: unknown, value: unknown) => {
  mockQueryData.set(keyOf(key), value);
};

const agent = (id: string, extra: Record<string, unknown> = {}) => ({
  id,
  name: `Agent ${id}`,
  tools: ['oldDomainTool', 'keepTool'],
  ...extra,
});

describe('agent mutation hooks', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    jest.restoreAllMocks();
    mockMutationConfigs.length = 0;
    mockQueryData.clear();
  });

  it('creates, updates, deletes, and duplicates agents in the cached list', async () => {
    seedQuery([QueryKeys.agents, defaultOrderQuery], {
      data: [agent('agent-1'), agent('agent-2')],
      has_more: false,
    });
    const onSuccess = jest.fn();

    mockService('createAgent', agent('agent-0'));
    const create = agentMutations.useCreateAgentMutation({ onSuccess });
    await create.mutationFn({ name: 'Agent agent-0' });
    create.onSuccess(agent('agent-0'), { name: 'Agent agent-0' }, 'ctx');
    expect(mockQueryData.get(keyOf([QueryKeys.agents, defaultOrderQuery])).data[0]).toMatchObject({
      id: 'agent-0',
    });

    mockService('updateAgent', agent('agent-1', { name: 'Updated' }));
    const update = agentMutations.useUpdateAgentMutation({ onSuccess });
    await update.mutationFn({ agent_id: 'agent-1', data: { name: 'Updated' } });
    update.onSuccess(agent('agent-1', { name: 'Updated' }), {
      agent_id: 'agent-1',
      data: { name: 'Updated' },
    });
    expect(mockQueryData.get(keyOf([QueryKeys.agent, 'agent-1']))).toMatchObject({
      name: 'Updated',
    });

    mockService('deleteAgent', undefined);
    const remove = agentMutations.useDeleteAgentMutation({ onSuccess });
    await remove.mutationFn({ agent_id: 'agent-2' });
    remove.onSuccess(undefined, { agent_id: 'agent-2' });
    expect(
      mockQueryData
        .get(keyOf([QueryKeys.agents, defaultOrderQuery]))
        .data.some((item) => item.id === 'agent-2'),
    ).toBe(false);
    expect(mockQueryClient.removeQueries).toHaveBeenCalledWith([QueryKeys.agent, 'agent-2']);

    seedQuery([QueryKeys.actions], [{ action_id: 'action-1' }]);
    mockService('duplicateAgent', {
      agent: agent('agent-copy'),
      actions: [{ action_id: 'action-copy' }],
    });
    const duplicate = agentMutations.useDuplicateAgentMutation({ onSuccess });
    await duplicate.mutationFn({ agent_id: 'agent-1' });
    duplicate.onSuccess(
      { agent: agent('agent-copy'), actions: [{ action_id: 'action-copy' }] },
      { agent_id: 'agent-1' },
    );
    expect(mockQueryData.get(keyOf([QueryKeys.agents, defaultOrderQuery])).data[0]).toMatchObject({
      id: 'agent-copy',
    });
    expect(mockQueryData.get(keyOf([QueryKeys.actions]))).toEqual([
      { action_id: 'action-1' },
      { action_id: 'action-copy' },
    ]);
    expect(onSuccess).toHaveBeenCalled();
  });

  it('uploads avatars and updates/deletes agent actions in caches', async () => {
    seedQuery([QueryKeys.agents, defaultOrderQuery], {
      data: [agent('agent-1')],
      has_more: false,
    });
    seedQuery([QueryKeys.agent, 'agent-1'], agent('agent-1'));
    seedQuery([QueryKeys.actions], [
      { action_id: 'action-1', metadata: { domain: 'oldDomain' } },
    ]);

    mockService('uploadAgentAvatar', agent('agent-1'));
    const upload = agentMutations.useUploadAgentAvatarMutation();
    await upload.mutationFn({
      agent_id: 'agent-1',
      postCreation: true,
      formData: new FormData(),
    });
    expect(dataService.uploadAgentAvatar).toHaveBeenCalledWith(
      expect.not.objectContaining({ postCreation: true }),
    );

    mockService('updateAgentAction', [
      agent('agent-1', { name: 'Action owner' }),
      { action_id: 'action-2', metadata: { domain: 'newDomain' } },
    ]);
    const updateAction = agentMutations.useUpdateAgentAction();
    await updateAction.mutationFn({ agent_id: 'agent-1', action_id: '' });
    updateAction.onSuccess(
      [
        agent('agent-1', { name: 'Action owner' }),
        { action_id: 'action-2', metadata: { domain: 'newDomain' } },
      ],
      { agent_id: 'agent-1', action_id: '' },
    );
    expect(mockQueryData.get(keyOf([QueryKeys.agent, 'agent-1']))).toMatchObject({
      name: 'Action owner',
    });
    expect(mockQueryData.get(keyOf([QueryKeys.actions])).map((action) => action.action_id)).toContain(
      'action-2',
    );

    mockService('deleteAgentAction', undefined);
    const deleteAction = agentMutations.useDeleteAgentAction();
    await deleteAction.mutationFn({ agent_id: 'agent-1', action_id: 'action-1' });
    deleteAction.onSuccess(undefined, { agent_id: 'agent-1', action_id: 'action-1' });

    expect(mockQueryData.get(keyOf([QueryKeys.actions]))).toEqual([
      { action_id: 'action-2', metadata: { domain: 'newDomain' } },
    ]);
    expect(mockQueryData.get(keyOf([QueryKeys.agent, 'agent-1'])).tools).toEqual(['keepTool']);
    expect(mockQueryData.get(keyOf([QueryKeys.agents, defaultOrderQuery])).data[0].tools).toEqual([
      'keepTool',
    ]);
  });
});

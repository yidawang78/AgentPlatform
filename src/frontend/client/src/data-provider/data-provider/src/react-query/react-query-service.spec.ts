const mockQueries: any[] = [];
const mockMutations: any[] = [];

const mockQueryClient = {
  invalidateQueries: jest.fn(),
  setQueryData: jest.fn(),
};

const normalizeMutationConfig = (args: unknown[]) => {
  if (typeof args[0] === 'function') {
    return { mutationFn: args[0], ...((args[1] as object | undefined) ?? {}) };
  }
  return args[0];
};

jest.mock('@tanstack/react-query', () => ({
  useQuery: (...args: unknown[]) => {
    const config = { queryKey: args[0], queryFn: args[1], options: args[2] };
    mockQueries.push(config);
    return config;
  },
  useMutation: (...args: unknown[]) => {
    const config = normalizeMutationConfig(args);
    mockMutations.push(config);
    return config;
  },
  useQueryClient: () => mockQueryClient,
}));

import * as hooks from './react-query-service';
import * as dataService from '../data-service';
import { defaultOrderQuery } from '../types/assistants';
import { EModelEndpoint } from '../schemas';
import { QueryKeys } from '../keys';

const mockService = (name: keyof typeof dataService, value: unknown) =>
  jest.spyOn(dataService, name as never).mockResolvedValue(value as never);

describe('react-query service hooks', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    jest.restoreAllMocks();
    mockQueries.length = 0;
    mockMutations.length = 0;
  });

  it('wires read queries to the expected query keys and data service calls', async () => {
    const queryCases: Array<[() => any, keyof typeof dataService, unknown, unknown[]]> = [
      [
        () => hooks.useGetMessagesByConvoId('convo-1', 'share-token'),
        'getMessagesByConvoId',
        [{ messageId: 'm1' }],
        [QueryKeys.messages, 'convo-1'],
      ],
      [
        () => hooks.useGetSharedMessages('share-1'),
        'getSharedMessages',
        { messages: [] },
        [QueryKeys.sharedMessages, 'share-1'],
      ],
      [
        () => hooks.useGetConversationByIdQuery('convo-1'),
        'getConversationById',
        { conversationId: 'convo-1' },
        [QueryKeys.conversation, 'convo-1'],
      ],
      [() => hooks.useGetModelsQuery(), 'getModels', { openAI: ['gpt-4'] }, [QueryKeys.models]],
      [
        () => hooks.useSearchQuery('hello', '2'),
        'searchConversations',
        { results: [] },
        [QueryKeys.searchResults, '2', 'hello'],
      ],
      [
        () => hooks.useAvailablePluginsQuery(),
        'getAvailablePlugins',
        [],
        [QueryKeys.availablePlugins],
      ],
      [
        () => hooks.useGetCustomConfigSpeechQuery(),
        'getCustomConfigSpeech',
        { enabled: true },
        [QueryKeys.customConfigSpeech],
      ],
    ];

    for (const [createHook, serviceName, result, queryKey] of queryCases) {
      const serviceSpy = mockService(serviceName, result);
      const query = createHook();
      await expect(query.queryFn()).resolves.toBe(result);
      expect(query.queryKey).toEqual(queryKey);
      expect(serviceSpy).toHaveBeenCalled();
    }

    expect(dataService.getMessagesByConvoId).toHaveBeenCalledWith('convo-1', 'share-token');
    expect(dataService.searchConversations).toHaveBeenCalledWith('hello', '2');
  });

  it('normalizes shared link cache data on successful shared-link reads', () => {
    hooks.useGetSharedLinkQuery('convo-1');
    const query = mockQueries.at(-1);
    query.options.onSuccess({
      conversationId: 'convo-1',
      shareId: 'share-1',
      title: 'Shared conversation',
    });
    expect(mockQueryClient.setQueryData).toHaveBeenCalledWith([QueryKeys.sharedLinks, 'convo-1'], {
      conversationId: 'convo-1',
      shareId: 'share-1',
    });
  });

  it('returns empty user key data without hitting the service when the key name is blank', async () => {
    const serviceSpy = mockService('userKeyQuery', { expiresAt: 'tomorrow' });

    const blank = hooks.useUserKeyQuery('');
    await expect(blank.queryFn()).resolves.toEqual({ expiresAt: '' });
    expect(serviceSpy).not.toHaveBeenCalled();

    const named = hooks.useUserKeyQuery('openai');
    await expect(named.queryFn()).resolves.toEqual({ expiresAt: 'tomorrow' });
    expect(serviceSpy).toHaveBeenCalledWith('openai');
  });

  it('invalidates expected caches after common mutation successes', async () => {
    const mutationCases: Array<[() => any, keyof typeof dataService, unknown, unknown, unknown[]]> = [
      [
        () => hooks.useAbortRequestWithMessage(),
        'abortRequestWithMessage',
        { endpoint: 'openAI', abortKey: 'a', message: 'stop' },
        undefined,
        [QueryKeys.balance],
      ],
      [
        () => hooks.useGetConversationByIdMutation('convo-1'),
        'getConversationById',
        undefined,
        { conversationId: 'convo-1' },
        [QueryKeys.conversation, 'convo-1'],
      ],
      [
        () => hooks.useUpdateMessageMutation('convo-1'),
        'updateMessage',
        { conversationId: 'convo-1', messageId: 'm1', text: 'hello' },
        { ok: true },
        [QueryKeys.messages, 'convo-1'],
      ],
      [
        () => hooks.useUpdateMessageContentMutation('convo-1'),
        'updateMessageContent',
        { conversationId: 'convo-1', messageId: 'm1', index: 0, text: 'hello' },
        { ok: true },
        [QueryKeys.messages, 'convo-1'],
      ],
      [
        () => hooks.useUpdateUserKeysMutation(),
        'updateUserKey',
        { name: 'openai', value: 'sk' },
        { ok: true },
        [QueryKeys.name, 'openai'],
      ],
      [
        () => hooks.useClearConversationsMutation(),
        'clearAllConversations',
        undefined,
        { ok: true },
        [QueryKeys.allConversations],
      ],
      [
        () => hooks.useCreatePresetMutation(),
        'createPreset',
        { presetId: 'preset-1' },
        { presetId: 'preset-1' },
        [QueryKeys.presets],
      ],
      [
        () => hooks.useDeletePresetMutation(),
        'deletePreset',
        { presetId: 'preset-1' },
        { ok: true },
        [QueryKeys.presets],
      ],
      [
        () => hooks.useUpdateTokenCountMutation(),
        'updateTokenCount',
        { text: 'hello' },
        { count: 1 },
        [QueryKeys.tokenCount],
      ],
    ];

    for (const [createHook, serviceName, variables, result, invalidatedKey] of mutationCases) {
      const serviceSpy = mockService(serviceName, result);
      const mutation = createHook();
      await expect(mutation.mutationFn(variables)).resolves.toBe(result);
      mutation.onSuccess?.(result, variables);
      expect(serviceSpy).toHaveBeenCalled();
      expect(mockQueryClient.invalidateQueries).toHaveBeenCalledWith(invalidatedKey);
      mockQueryClient.invalidateQueries.mockClear();
    }

    expect(dataService.abortRequestWithMessage).toHaveBeenCalledWith('openAI', 'a', 'stop');
    expect(dataService.updateTokenCount).toHaveBeenCalledWith('hello');
  });

  it('invalidates assistant caches when revoking assistant keys', async () => {
    mockService('revokeUserKey', { ok: true });
    const revokeAssistant = hooks.useRevokeUserKeyMutation(EModelEndpoint.assistants);
    await revokeAssistant.mutationFn();
    revokeAssistant.onSuccess();

    expect(mockQueryClient.invalidateQueries).toHaveBeenCalledWith([
      QueryKeys.name,
      EModelEndpoint.assistants,
    ]);
    expect(mockQueryClient.invalidateQueries).toHaveBeenCalledWith([
      QueryKeys.assistants,
      EModelEndpoint.assistants,
      defaultOrderQuery,
    ]);
    expect(mockQueryClient.invalidateQueries).toHaveBeenCalledWith([QueryKeys.actions]);

    mockQueryClient.invalidateQueries.mockClear();
    mockService('revokeAllUserKeys', { ok: true });
    const revokeAll = hooks.useRevokeAllUserKeysMutation();
    await revokeAll.mutationFn();
    revokeAll.onSuccess();

    expect(mockQueryClient.invalidateQueries).toHaveBeenCalledWith([QueryKeys.name]);
    expect(mockQueryClient.invalidateQueries).toHaveBeenCalledWith([
      QueryKeys.assistants,
      EModelEndpoint.azureAssistants,
      defaultOrderQuery,
    ]);
  });

  it('invalidates user cache and delegates option callbacks for user updates', async () => {
    const registerSuccess = jest.fn();
    mockService('register', { user: { id: 'user-1' } });
    const register = hooks.useRegisterUserMutation({ onSuccess: registerSuccess });
    await register.mutationFn({ email: 'a@example.com', password: 'secret', name: 'Ada' });
    register.onSuccess({ user: { id: 'user-1' } }, {
      email: 'a@example.com',
      password: 'secret',
      name: 'Ada',
    });
    expect(mockQueryClient.invalidateQueries).toHaveBeenCalledWith([QueryKeys.user]);
    expect(registerSuccess).toHaveBeenCalled();

    const pluginSuccess = jest.fn();
    mockService('updateUserPlugins', { id: 'user-1' });
    const updatePlugins = hooks.useUpdateUserPluginsMutation({ onSuccess: pluginSuccess });
    await updatePlugins.mutationFn({ plugins: ['plugin-1'] });
    updatePlugins.onSuccess({ id: 'user-1' }, { plugins: ['plugin-1'] }, 'ctx');
    expect(mockQueryClient.invalidateQueries).toHaveBeenCalledWith([QueryKeys.user]);
    expect(pluginSuccess).toHaveBeenCalledWith({ id: 'user-1' }, { plugins: ['plugin-1'] }, 'ctx');
  });

  it('wires password reset mutations to data service calls', async () => {
    mockService('requestPasswordReset', { ok: true });
    mockService('resetPassword', { ok: true });

    const requestReset = hooks.useRequestPasswordResetMutation();
    await requestReset.mutationFn({ email: 'a@example.com' });
    expect(dataService.requestPasswordReset).toHaveBeenCalledWith({ email: 'a@example.com' });

    const reset = hooks.useResetPasswordMutation();
    await reset.mutationFn({ userId: 'u1', token: 't', password: 'secret' });
    expect(dataService.resetPassword).toHaveBeenCalledWith({
      userId: 'u1',
      token: 't',
      password: 'secret',
    });
  });
});

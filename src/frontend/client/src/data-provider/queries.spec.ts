const mockQueries: any[] = [];
const mockInfiniteQueries: any[] = [];

let mockQueriesEnabled = true;
const mockQueryClient = {
  getQueryData: jest.fn(),
};

const normalizeQueryConfig = (args: unknown[]) => {
  if (Array.isArray(args[0])) {
    return { queryKey: args[0], queryFn: args[1], options: args[2] ?? {} };
  }
  return args[0] as any;
};

jest.mock('@tanstack/react-query', () => ({
  useQuery: (...args: unknown[]) => {
    const config = normalizeQueryConfig(args);
    mockQueries.push(config);
    return config;
  },
  useInfiniteQuery: (...args: unknown[]) => {
    const config = normalizeQueryConfig(args);
    mockInfiniteQueries.push(config);
    return config;
  },
  useQueryClient: () => mockQueryClient,
}));

jest.mock('recoil', () => ({
  useRecoilValue: () => mockQueriesEnabled,
  atom: (config: unknown) => config,
  atomFamily: (config: unknown) => config,
  selector: (config: unknown) => config,
  selectorFamily: (config: unknown) => config,
}));

jest.mock('~/api', () => ({
  getWorkbenchModelListApi: jest.fn(),
}));

jest.mock('~/api/linsight', () => ({
  inviteCode: jest.fn(),
}));

import * as hooks from './queries';
import { getWorkbenchModelListApi } from '~/api';
import { inviteCode } from '~/api/linsight';
import {
  dataService,
  defaultAssistantsVersion,
  defaultOrderQuery,
  EModelEndpoint,
  QueryKeys,
} from '~/data-provider/data-provider/src';

const mockService = (name: keyof typeof dataService, value: unknown) =>
  jest.spyOn(dataService, name as never).mockResolvedValue(value as never);

describe('frontend data-provider query hooks', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    jest.restoreAllMocks();
    mockQueries.length = 0;
    mockInfiniteQueries.length = 0;
    mockQueriesEnabled = true;
  });

  it('wires simple read queries to expected query keys and services', async () => {
    const cases: Array<[() => any, keyof typeof dataService, unknown, unknown[]]> = [
      [() => hooks.useGetPresetsQuery(), 'getPresets', [{ presetId: 'p1' }], [QueryKeys.presets]],
      [
        () => hooks.useGetEndpointsConfigOverride(),
        'getEndpointsConfigOverride',
        { openAI: true },
        [QueryKeys.endpointsConfigOverride],
      ],
      [
        () => hooks.useConversationTagsQuery(),
        'getConversationTags',
        [{ tag: 'ops' }],
        [QueryKeys.conversationTags],
      ],
      [
        () => hooks.useVoicesQuery(),
        'getVoices',
        { voices: ['Alice'] },
        [QueryKeys.voices],
      ],
      [
        () => hooks.useCustomConfigSpeechQuery(),
        'getCustomConfigSpeech',
        { enabled: true },
        [QueryKeys.customConfigSpeech],
      ],
      [
        () => hooks.useGetPromptGroup('group-1'),
        'getPromptGroup',
        { id: 'group-1' },
        [QueryKeys.promptGroup, 'group-1'],
      ],
      [
        () => hooks.useGetPrompts({ groupId: 'group-1' } as any),
        'getPrompts',
        [{ id: 'prompt-1' }],
        [QueryKeys.prompts, 'group-1'],
      ],
      [
        () => hooks.useGetAllPromptGroups(),
        'getAllPromptGroups',
        { data: [] },
        [QueryKeys.allPromptGroups],
      ],
      [
        () => hooks.useGetCategories(),
        'getCategories',
        ['common'],
        [QueryKeys.categories],
      ],
      [
        () => hooks.useGetRandomPrompts({ limit: 2 } as any),
        'getRandomPrompts',
        [{ id: 'prompt-1' }],
        [QueryKeys.randomPrompts],
      ],
      [
        () => hooks.useUserTermsQuery(),
        'getUserTerms',
        { terms: [] },
        [QueryKeys.userTerms],
      ],
    ];

    for (const [createHook, serviceName, result, queryKey] of cases) {
      const serviceSpy = mockService(serviceName, result);
      const query = createHook();
      await expect(query.queryFn()).resolves.toBe(result);
      expect(query.queryKey).toEqual(queryKey);
      expect(serviceSpy).toHaveBeenCalled();
    }

    expect(dataService.getPrompts).toHaveBeenCalledWith({ groupId: 'group-1' });
    expect(dataService.getRandomPrompts).toHaveBeenCalledWith({ limit: 2 });
  });

  it('reads a conversation from the infinite-query cache before falling back to the service', async () => {
    const cachedConversation = { conversationId: 'cached', title: 'Cached' };
    mockQueryClient.getQueryData.mockReturnValue({
      pages: [{ conversations: [cachedConversation] }],
    });
    const serviceSpy = mockService('getConversationById', { conversationId: 'remote' });

    const cached = hooks.useGetConvoIdQuery('cached');
    expect(cached.queryFn()).toBe(cachedConversation);
    expect(serviceSpy).not.toHaveBeenCalled();

    mockQueryClient.getQueryData.mockReturnValue({
      pages: [{ conversations: [{ conversationId: 'other' }] }],
    });
    const remote = hooks.useGetConvoIdQuery('missing');
    await expect(remote.queryFn()).resolves.toEqual({ conversationId: 'remote' });
    expect(serviceSpy).toHaveBeenCalledWith('missing');
  });

  it('normalizes infinite query params and next-page cursors', async () => {
    mockService('listConversationsByQuery', { pageNumber: '1', pages: '3' });
    const search = hooks.useSearchInfiniteQuery({ searchQuery: 'hello' });
    await expect(search.queryFn({ pageParam: '2' })).resolves.toEqual({
      pageNumber: '1',
      pages: '3',
    });
    expect(search.queryKey).toEqual([QueryKeys.searchConversations, { searchQuery: 'hello' }]);
    expect(search.options.getNextPageParam({ pageNumber: '2', pages: '3' })).toBe(3);
    expect(search.options.getNextPageParam({ pageNumber: '3', pages: '3' })).toBeUndefined();
    expect(dataService.listConversationsByQuery).toHaveBeenCalledWith({
      searchQuery: 'hello',
      pageNumber: '2',
    });

    mockService('listConversations', { pageNumber: '1', pages: '1' });
    const conversations = hooks.useConversationsInfiniteQuery({ isArchived: true } as any, {
      enabled: true,
    } as any);
    await expect(conversations.queryFn({ pageParam: 4 })).resolves.toEqual({
      pageNumber: '1',
      pages: '1',
    });
    expect(conversations.queryKey).toEqual([QueryKeys.archivedConversations]);
    expect(conversations.options.enabled).toBe(false);
    expect(dataService.listConversations).toHaveBeenCalledWith({
      isArchived: true,
      pageNumber: '4',
      tags: [],
    });
  });

  it('wires shared-links and prompt-groups infinite queries', async () => {
    mockService('listSharedLinks', { nextCursor: 'next' });
    const sharedLinks = hooks.useSharedLinksQuery({
      pageSize: 20,
      isPublic: true,
      search: 'ops',
      sortBy: 'createdAt',
      sortDirection: 'desc',
    } as any);
    await expect(sharedLinks.queryFn({ pageParam: 'cursor-1' })).resolves.toEqual({
      nextCursor: 'next',
    });
    expect(sharedLinks.queryKey).toEqual([
      QueryKeys.sharedLinks,
      {
        pageSize: 20,
        isPublic: true,
        search: 'ops',
        sortBy: 'createdAt',
        sortDirection: 'desc',
      },
    ]);
    expect(sharedLinks.getNextPageParam({ nextCursor: 'next' })).toBe('next');

    mockService('getPromptGroups', { pageNumber: '1', pages: '2' });
    const promptGroups = hooks.usePromptGroupsInfiniteQuery({ name: 'n', category: '' } as any);
    await promptGroups.queryFn({});
    expect(promptGroups.queryKey).toEqual([QueryKeys.promptGroups, 'n', '', undefined]);
    expect(dataService.getPromptGroups).toHaveBeenCalledWith({
      name: 'n',
      category: '',
      pageNumber: '1',
      pageSize: '10',
    });
    expect(promptGroups.options.getNextPageParam({ pageNumber: '1', pages: '2' })).toBe(2);
  });

  it('derives assistant query enablement from endpoint config and user keys', async () => {
    mockQueryClient.getQueryData.mockImplementation((key: unknown[]) => {
      if (key[0] === QueryKeys.endpoints) {
        return {
          [EModelEndpoint.assistants]: { userProvide: true, version: 'v2' },
          [EModelEndpoint.azureAssistants]: { userProvide: false },
          [EModelEndpoint.agents]: {},
        };
      }
      if (key[0] === QueryKeys.name && key[1] === EModelEndpoint.assistants) {
        return { expiresAt: 'tomorrow' };
      }
      return undefined;
    });

    mockService('getAvailableTools', [{ name: 'tool' }]);
    const tools = hooks.useAvailableToolsQuery(EModelEndpoint.assistants);
    await expect(tools.queryFn()).resolves.toEqual([{ name: 'tool' }]);
    expect(tools.options.enabled).toBe(true);
    expect(dataService.getAvailableTools).toHaveBeenCalledWith(EModelEndpoint.assistants, 'v2');

    mockService('listAssistants', { data: [] });
    const assistants = hooks.useListAssistantsQuery(EModelEndpoint.azureAssistants);
    await assistants.queryFn();
    expect(assistants.queryKey).toEqual([
      QueryKeys.assistants,
      EModelEndpoint.azureAssistants,
      defaultOrderQuery,
    ]);
    expect(assistants.options.enabled).toBe(true);
    expect(dataService.listAssistants).toHaveBeenCalledWith(
      { ...defaultOrderQuery, endpoint: EModelEndpoint.azureAssistants },
      defaultAssistantsVersion[EModelEndpoint.azureAssistants],
    );

    mockService('getAssistantById', { id: 'asst-1' });
    const assistant = hooks.useGetAssistantByIdQuery(EModelEndpoint.assistants, 'asst-1', {
      enabled: false,
    } as any);
    await assistant.queryFn();
    expect(assistant.options.enabled).toBe(false);
    expect(dataService.getAssistantById).toHaveBeenCalledWith({
      endpoint: EModelEndpoint.assistants,
      assistant_id: 'asst-1',
      version: 'v2',
    });
  });

  it('allows agents actions but disables docs when endpoint prerequisites are missing', async () => {
    mockQueryClient.getQueryData.mockReturnValue({});
    mockService('getActions', [{ action_id: 'a1' }]);
    const actions = hooks.useGetActionsQuery(EModelEndpoint.agents);
    await expect(actions.queryFn()).resolves.toEqual([{ action_id: 'a1' }]);
    expect(actions.options.enabled).toBe(true);

    mockService('getAssistantDocs', []);
    const docs = hooks.useGetAssistantDocsQuery(EModelEndpoint.assistants);
    await docs.queryFn();
    expect(docs.options.enabled).toBe(false);
  });

  it('selects linsight count and normalizes historical workbench model responses', async () => {
    (inviteCode as jest.Mock).mockResolvedValue({ data: { count: 3 } });
    const linsight = hooks.useGetUserLinsightCountQuery();
    await expect(linsight.queryFn()).resolves.toEqual({ data: { count: 3 } });
    expect(linsight.select({ data: { count: 3 } })).toEqual({ count: 3 });
    expect(linsight.enabled).toBe(false);

    const response = { data: { llm_model: { qwen: {} } } };
    (getWorkbenchModelListApi as jest.Mock).mockResolvedValue(response);
    const models = hooks.useGetWorkbenchModelsQuery();
    await expect(models.queryFn()).resolves.toBe(response);
    expect(models.select(response)).toEqual({ llm_model: { qwen: {} }, asr_model: {} });

    const ttsOnly = { data: { asr_model: { paraformer: {} } } };
    expect(models.select(ttsOnly)).toEqual({
      asr_model: { paraformer: {} },
      tts_model: {},
    });
  });
});

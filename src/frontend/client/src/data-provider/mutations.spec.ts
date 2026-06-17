const mockMutationConfigs: any[] = [];
const mockQueryData = new Map<string, any>();
const mockRefetch = jest.fn();
const mockArchiveRefetch = jest.fn();
const mockConversationTagsRefetch = jest.fn();
const mockUpdateTagsInConversation = jest.fn();
const mockReplaceTagsInAllConversations = jest.fn();

const keyOf = (key: unknown) => JSON.stringify(key);

const mockQueryClient = {
  cancelQueries: jest.fn(),
  invalidateQueries: jest.fn(),
  refetchQueries: jest.fn(),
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
  getQueryCache: jest.fn(() => ({
    findAll: jest.fn((queryKey: unknown[]) =>
      Array.from(mockQueryData.keys())
        .map((key) => JSON.parse(key))
        .filter((key) => Array.isArray(key) && key[0] === queryKey[0])
        .map((queryKey) => ({ queryKey })),
    ),
  })),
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

jest.mock('./queries', () => ({
  useConversationTagsQuery: () => ({ refetch: mockConversationTagsRefetch }),
  useConversationsInfiniteQuery: (params?: { isArchived?: boolean }) => ({
    refetch: params?.isArchived ? mockArchiveRefetch : mockRefetch,
  }),
}));

jest.mock('~/hooks/Conversations/useUpdateTagsInConvo', () => ({
  __esModule: true,
  default: () => ({
    updateTagsInConversation: mockUpdateTagsInConversation,
    replaceTagsInAllConversations: mockReplaceTagsInAllConversations,
  }),
}));

jest.mock('~/utils', () => {
  const actual = jest.requireActual('~/utils');
  return {
    ...actual,
    logger: { log: jest.fn() },
  };
});

import * as mutations from './mutations';
import {
  Constants,
  dataService,
  defaultOrderQuery,
  EModelEndpoint,
  QueryKeys,
} from '~/data-provider/data-provider/src';

const mockService = (name: keyof typeof dataService, value: unknown) =>
  jest.spyOn(dataService, name as never).mockResolvedValue(value as never);

const seedQuery = (key: unknown, value: unknown) => {
  mockQueryData.set(keyOf(key), value);
};

const conversation = (id: string, extra: Record<string, unknown> = {}) => ({
  conversationId: id,
  _id: id,
  title: `Conversation ${id}`,
  tags: [],
  messages: [],
  createdAt: '2026-01-01',
  updatedAt: '2026-01-01',
  ...extra,
});

const conversationData = (items = [conversation('c1')]) => ({
  pages: [{ conversations: items, pageNumber: '1', pageSize: 40, pages: '1' }],
  pageParams: [null],
});

describe('data-provider mutation hooks', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    jest.restoreAllMocks();
    mockMutationConfigs.length = 0;
    mockQueryData.clear();
  });

  it('wires simple mutation hooks to their dataService methods', async () => {
    const formData = new FormData();
    const cases: Array<[() => any, keyof typeof dataService, unknown]> = [
      [() => mutations.useUpdatePresetMutation(), 'updatePreset', { presetId: 'p1' }],
      [() => mutations.useDeletePresetMutation(), 'deletePreset', { presetId: 'p1' }],
      [() => mutations.useUploadAvatarMutation(), 'uploadAvatar', formData],
      [() => mutations.useSpeechToTextMutation(), 'speechToText', formData],
      [() => mutations.useTextToSpeechMutation(), 'textToSpeech', formData],
      [() => mutations.useVerifyEmailMutation(), 'verifyEmail', { token: 'token' }],
      [() => mutations.useResendVerificationEmail(), 'resendVerificationEmail', { email: 'a@b.com' }],
    ];

    for (const [createHook, serviceName, payload] of cases) {
      const serviceSpy = mockService(serviceName, { ok: serviceName });
      const config = createHook();
      await expect(config.mutationFn(payload)).resolves.toEqual({ ok: serviceName });
      expect(serviceSpy).toHaveBeenCalledWith(payload);
    }
  });

  it('updates conversation caches after title and conversation mutations', async () => {
    seedQuery([QueryKeys.conversation, 'c1'], conversation('c1', { title: 'Old' }));
    seedQuery([QueryKeys.allConversations], conversationData([conversation('c1', { title: 'Old' })]));
    mockService('genTitle', { title: 'New title' });

    const genTitle = mutations.useGenTitleMutation();
    await genTitle.mutationFn({ conversationId: 'c1' });
    genTitle.onSuccess({ title: 'New title' }, { conversationId: 'c1' });

    expect(mockQueryData.get(keyOf([QueryKeys.conversation, 'c1']))).toMatchObject({
      title: 'New title',
    });
    expect(mockQueryData.get(keyOf([QueryKeys.allConversations])).pages[0].conversations[0]).toMatchObject({
      title: 'New title',
    });

    mockService('updateConversation', { ok: true });
    const updateConvo = mutations.useUpdateConversationMutation('c1');
    await updateConvo.mutationFn({
      conversationId: 'c1',
      title: 'Renamed',
      flowType: 'workflow',
    });
    updateConvo.onSuccess({ ok: true }, {
      conversationId: 'c1',
      title: 'Renamed',
      flowType: 'workflow',
    });

    expect(mockQueryData.get(keyOf([QueryKeys.conversation, 'c1']))).toMatchObject({
      conversationId: 'c1',
      title: 'Renamed',
    });
  });

  it('handles shared-link create, update, delete, rollback, and refetch callbacks', async () => {
    seedQuery([QueryKeys.sharedLinks, 'list'], {
      pages: [
        {
          links: [
            { shareId: 'share-1', conversationId: 'c1' },
            { shareId: 'share-2', conversationId: 'c2' },
          ],
        },
      ],
      pageParams: [null],
    });

    const created = { shareId: 'share-1', conversationId: 'c1', title: 'Shared' };
    mockService('createSharedLink', created);
    const createSuccess = jest.fn();
    const create = mutations.useCreateSharedLinkMutation({ onSuccess: createSuccess });
    expect(() => create.mutationFn({ conversationId: '' })).toThrow('Conversation ID is required');
    await expect(create.mutationFn({ conversationId: 'c1' })).resolves.toBe(created);
    create.onSuccess(created, { conversationId: 'c1' }, 'ctx');
    expect(mockQueryData.get(keyOf([QueryKeys.sharedLinks, 'c1']))).toBe(created);
    expect(createSuccess).toHaveBeenCalledWith(created, { conversationId: 'c1' }, 'ctx');

    mockService('updateSharedLink', created);
    const update = mutations.useUpdateSharedLinkMutation();
    expect(() => update.mutationFn({ shareId: '' })).toThrow('Share ID is required');
    await expect(update.mutationFn({ shareId: 'share-1' })).resolves.toBe(created);
    update.onSuccess(created, { shareId: 'share-1' });
    expect(mockQueryData.get(keyOf([QueryKeys.sharedLinks, 'c1']))).toBe(created);

    mockService('deleteSharedLink', { acknowledged: true });
    const deleteSuccess = jest.fn();
    const remove = mutations.useDeleteSharedLinkMutation({ onSuccess: deleteSuccess });
    const context = await remove.onMutate({ shareId: 'share-1' });
    expect(mockQueryData.get(keyOf([QueryKeys.sharedLinks, 'list'])).pages[0].links).toEqual([
      { shareId: 'share-2', conversationId: 'c2' },
    ]);
    remove.onError(new Error('failed'), { shareId: 'share-1' }, context);
    expect(mockQueryData.get(keyOf([QueryKeys.sharedLinks, 'list'])).pages[0].links).toHaveLength(2);
    remove.onSettled();
    remove.onSuccess({ acknowledged: true }, { shareId: 'share-1' });
    await remove.mutationFn({ shareId: 'share-1' });

    expect(deleteSuccess).toHaveBeenCalledWith({ acknowledged: true }, { shareId: 'share-1' });
    expect(mockQueryClient.invalidateQueries).toHaveBeenCalledWith({
      queryKey: [QueryKeys.sharedLinks],
      exact: false,
    });
    expect(mockQueryClient.refetchQueries).toHaveBeenCalledWith({
      queryKey: [QueryKeys.sharedLinks],
      exact: true,
    });
  });

  it('updates conversation tag caches and related conversations', async () => {
    seedQuery([QueryKeys.conversationTags], [{ tag: 'old', position: 2, count: 1 }]);
    seedQuery([QueryKeys.conversation, 'c1'], conversation('c1', { tags: ['old'] }));
    mockService('createConversationTag', { tag: 'new', position: 1, count: 1 });

    const createTagSuccess = jest.fn();
    const createTag = mutations.useConversationTagMutation({
      context: 'spec',
      options: { onSuccess: createTagSuccess },
    });
    await createTag.mutationFn({ tag: 'new', addToConversation: true, conversationId: 'c1' });
    createTag.onSuccess(
      { tag: 'new', position: 1, count: 1 },
      { tag: 'new', addToConversation: true, conversationId: 'c1' },
    );

    expect(mockQueryData.get(keyOf([QueryKeys.conversationTags])).map((item) => item.tag)).toEqual([
      'new',
      'old',
    ]);
    expect(mockUpdateTagsInConversation).toHaveBeenCalledWith('c1', ['old', 'new']);
    expect(createTagSuccess).toHaveBeenCalled();

    mockService('updateConversationTag', { tag: 'renamed', position: 2, count: 1 });
    const updateTag = mutations.useConversationTagMutation({ context: 'spec', tag: 'old' });
    await updateTag.mutationFn({ tag: 'renamed' });
    updateTag.onSuccess({ tag: 'renamed', position: 2, count: 1 }, { tag: 'renamed' });
    expect(mockReplaceTagsInAllConversations).toHaveBeenCalledWith('old', 'renamed');

    seedQuery([QueryKeys.allConversations], conversationData([
      conversation('c1', { tags: ['renamed', 'keep'] }),
      conversation('c2', { tags: ['keep'] }),
    ]));
    seedQuery([QueryKeys.conversation, 'c1'], conversation('c1', { tags: ['renamed', 'keep'] }));
    mockService('deleteConversationTag', { tag: 'renamed' });
    const deleteTagSuccess = jest.fn();
    const deleteTag = mutations.useDeleteConversationTagMutation({ onSuccess: deleteTagSuccess });
    await deleteTag.mutationFn('renamed');
    deleteTag.onSuccess({ tag: 'renamed' }, 'renamed', 'ctx');

    expect(mockQueryData.get(keyOf([QueryKeys.conversationTags])).map((item) => item.tag)).not.toContain(
      'renamed',
    );
    expect(mockQueryData.get(keyOf([QueryKeys.conversation, 'c1'])).tags).toEqual(['keep']);
    expect(deleteTagSuccess).toHaveBeenCalledWith({ tag: 'renamed' }, 'renamed', 'ctx');
  });

  it('updates conversation collections for delete, duplicate, fork, archive, and import mutations', async () => {
    seedQuery([QueryKeys.allConversations], conversationData([
      conversation('c1'),
      conversation('c2'),
    ]));
    seedQuery([QueryKeys.archivedConversations], conversationData([]));
    mockService('deleteConversation', { acknowledged: true });

    const deleteConvo = mutations.useDeleteConversationMutation();
    await deleteConvo.mutationFn({ conversationId: 'c1' });
    deleteConvo.onSuccess({ acknowledged: true }, { conversationId: 'c1' }, 'ctx');
    expect(mockQueryData.get(keyOf([QueryKeys.conversation, 'c1']))).toBeNull();
    expect(mockRefetch).toHaveBeenCalled();

    const duplicated = {
      conversation: conversation('copy-1'),
      messages: [{ messageId: 'm1' }],
    };
    mockService('duplicateConversation', duplicated);
    const duplicateConvo = mutations.useDuplicateConversationMutation();
    await duplicateConvo.mutationFn({ conversationId: 'c2' });
    duplicateConvo.onSuccess(duplicated, { conversationId: 'c2' });
    expect(mockQueryData.get(keyOf([QueryKeys.conversation, 'copy-1']))).toEqual(
      duplicated.conversation,
    );
    expect(mockQueryData.get(keyOf([QueryKeys.messages, 'copy-1']))).toEqual(duplicated.messages);

    const forked = { conversation: conversation('fork-1'), messages: [{ messageId: 'm2' }] };
    mockService('forkConversation', forked);
    const forkConvo = mutations.useForkConvoMutation();
    await forkConvo.mutationFn({ conversationId: 'c2' });
    forkConvo.onSuccess(forked, { conversationId: 'c2' });
    expect(mockQueryData.get(keyOf([QueryKeys.conversation, 'fork-1']))).toEqual(
      forked.conversation,
    );

    const archiveConvo = mutations.useArchiveConvoMutation();
    mockService('archiveConversation', conversation('c2', { isArchived: true }));
    await archiveConvo.mutationFn({ conversationId: 'c2', isArchived: true });
    archiveConvo.onSuccess(conversation('c2', { isArchived: true }), {
      conversationId: 'c2',
      isArchived: true,
    });
    expect(mockQueryData.get(keyOf([QueryKeys.conversation, 'c2']))).toBeNull();

    mockService('importConversationsFile', { ok: true });
    const importSuccess = jest.fn();
    const upload = mutations.useUploadConversationsMutation({ onSuccess: importSuccess });
    const formData = new FormData();
    await upload.mutationFn(formData);
    upload.onSuccess({ ok: true }, formData, 'ctx');
    expect(mockQueryClient.invalidateQueries).toHaveBeenCalledWith([QueryKeys.allConversations]);
    expect(importSuccess).toHaveBeenCalledWith({ ok: true }, formData, 'ctx');
  });

  it('updates assistant caches for create, update, delete, avatars, and actions', async () => {
    const endpoint = EModelEndpoint.assistants;
    seedQuery([QueryKeys.endpoints], { [endpoint]: { version: 2 } });
    seedQuery([QueryKeys.assistants, endpoint, defaultOrderQuery], {
      data: [{ id: 'asst-1', name: 'Old', tools: [{ function: { name: 'exampleTool' } }] }],
      has_more: false,
    });
    seedQuery([QueryKeys.assistantDocs, endpoint], [
      { assistant_id: 'asst-1', conversation_starters: ['old'] },
    ]);
    seedQuery([QueryKeys.actions], [
      { action_id: 'action-1', metadata: { domain: 'example' } },
    ]);

    mockService('createAssistant', { id: 'asst-2', name: 'New' });
    const createAssistant = mutations.useCreateAssistantMutation();
    await createAssistant.mutationFn({ endpoint, version: 2, name: 'New' });
    createAssistant.onSuccess(
      { id: 'asst-2', name: 'New' },
      { endpoint, version: 2, name: 'New' },
    );
    expect(mockQueryData.get(keyOf([QueryKeys.assistants, endpoint, defaultOrderQuery])).data[0]).toMatchObject({
      id: 'asst-2',
    });

    mockService('updateAssistant', { id: 'asst-1', name: 'Updated', conversation_starters: ['new'] });
    const updateAssistant = mutations.useUpdateAssistantMutation();
    await updateAssistant.mutationFn({
      assistant_id: 'asst-1',
      data: { endpoint, append_current_datetime: true },
    });
    updateAssistant.onSuccess(
      { id: 'asst-1', name: 'Updated', conversation_starters: ['new'] },
      { assistant_id: 'asst-1', data: { endpoint, append_current_datetime: true } },
    );
    expect(mockQueryData.get(keyOf([QueryKeys.assistantDocs, endpoint]))[0]).toMatchObject({
      conversation_starters: ['new'],
      append_current_datetime: true,
    });

    mockService('deleteAssistant', undefined);
    const deleteAssistant = mutations.useDeleteAssistantMutation();
    await deleteAssistant.mutationFn({ assistant_id: 'asst-1', model: 'gpt-4', endpoint });
    deleteAssistant.onSuccess(undefined, { assistant_id: 'asst-1', model: 'gpt-4', endpoint });
    expect(
      mockQueryData
        .get(keyOf([QueryKeys.assistants, endpoint, defaultOrderQuery]))
        .data.some((assistant) => assistant.id === 'asst-1'),
    ).toBe(false);

    mockService('uploadAssistantAvatar', { id: 'asst-2' });
    const uploadAvatar = mutations.useUploadAssistantAvatarMutation();
    await uploadAvatar.mutationFn({
      assistant_id: 'asst-2',
      endpoint,
      model: 'gpt-4',
      version: 2,
      postCreation: true,
      formData: new FormData(),
    });
    expect(dataService.uploadAssistantAvatar).toHaveBeenCalledWith(
      expect.not.objectContaining({ postCreation: true }),
    );

    mockService('updateAction', [
      { action_id: 'unused' },
      { id: 'asst-2', name: 'Action owner' },
      { action_id: 'action-2', metadata: { domain: 'new' } },
    ]);
    const updateAction = mutations.useUpdateAction();
    await updateAction.mutationFn({ assistant_id: 'asst-2', endpoint, action_id: '' });
    updateAction.onSuccess(
      [
        { action_id: 'unused' },
        { id: 'asst-2', name: 'Action owner' },
        { action_id: 'action-2', metadata: { domain: 'new' } },
      ],
      { assistant_id: 'asst-2', endpoint, action_id: '' },
    );
    expect(mockQueryData.get(keyOf([QueryKeys.actions])).map((action) => action.action_id)).toContain(
      'action-2',
    );

    mockService('deleteAction', undefined);
    const deleteAction = mutations.useDeleteAction();
    await deleteAction.mutationFn({
      assistant_id: 'asst-2',
      action_id: 'action-2',
      model: 'gpt-4',
      endpoint,
    });
    deleteAction.onSuccess(undefined, {
      assistant_id: 'asst-2',
      action_id: 'action-2',
      model: 'gpt-4',
      endpoint,
    });
    expect(mockQueryData.get(keyOf([QueryKeys.actions])).map((action) => action.action_id)).not.toContain(
      'action-2',
    );
  });

  it('accepts user terms and updates the user terms cache', async () => {
    mockService('acceptTerms', { termsAccepted: true });
    const onSuccess = jest.fn();
    const acceptTerms = mutations.useAcceptTermsMutation({ onSuccess });

    await acceptTerms.mutationFn();
    acceptTerms.onSuccess({ termsAccepted: true }, undefined, 'ctx');

    expect(mockQueryData.get(keyOf([QueryKeys.userTerms]))).toEqual({ termsAccepted: true });
    expect(onSuccess).toHaveBeenCalledWith({ termsAccepted: true }, undefined, 'ctx');
  });
});

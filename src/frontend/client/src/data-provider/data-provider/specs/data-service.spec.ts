import request from '../src/request';
import * as service from '../src/data-service';
import { EModelEndpoint } from '../src/schemas';

jest.mock('../src/request', () => ({
  __esModule: true,
  default: {
    get: jest.fn(),
    getResponse: jest.fn(),
    post: jest.fn(),
    postMultiPart: jest.fn(),
    postTTS: jest.fn(),
    put: jest.fn(),
    delete: jest.fn(),
    deleteWithOptions: jest.fn(),
    patch: jest.fn(),
    refreshToken: jest.fn(),
    dispatchTokenUpdatedEvent: jest.fn(),
  },
}));

const mockedRequest = request as jest.Mocked<typeof request>;

describe('data-service request wrappers', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    window.isLinsight = false;
  });

  it('sends abort, key, auth, preset, and token requests to the expected endpoints', async () => {
    mockedRequest.post.mockResolvedValue({ ok: true });
    mockedRequest.delete.mockResolvedValue({ ok: true });
    mockedRequest.put.mockResolvedValue({ ok: true });
    mockedRequest.get.mockResolvedValue({ ok: true });

    await service.abortRequestWithMessage('openAI', 'abort-key', 'stop');
    await service.revokeUserKey('openai');
    await service.revokeAllUserKeys();
    await service.deleteUser();
    await service.updateTokenCount('hello');
    await service.login({ email: 'a@example.com', password: 'secret' });
    await service.logout();
    await service.register({ name: 'Ada', email: 'a@example.com', password: 'secret' });
    await service.requestPasswordReset({ email: 'a@example.com' });
    await service.resetPassword({ userId: 'user-1', token: 'token', password: 'secret' });
    await service.verifyEmail({ email: 'a@example.com', token: 'token' });
    await service.resendVerificationEmail({ email: 'a@example.com' });
    await service.updateUserPlugins({ plugins: ['plugin-1'] });
    await service.updateUserKey({ name: 'openai', value: 'sk-test' });

    expect(mockedRequest.post).toHaveBeenCalledWith('/api/ask/openAI/abort', {
      arg: { abortKey: 'abort-key', message: 'stop' },
    });
    expect(mockedRequest.delete).toHaveBeenCalledWith('/api/keys/openai');
    expect(mockedRequest.delete).toHaveBeenCalledWith('/api/keys?all=true');
    expect(mockedRequest.delete).toHaveBeenCalledWith('/api/user/delete');
    expect(mockedRequest.post).toHaveBeenCalledWith('/api/tokenizer', { arg: 'hello' });
    expect(mockedRequest.post).toHaveBeenCalledWith('/api/auth/login', {
      email: 'a@example.com',
      password: 'secret',
    });
    expect(mockedRequest.post).toHaveBeenCalledWith('/api/v1/user/logout');
    expect(mockedRequest.post).toHaveBeenCalledWith('/api/auth/register', {
      name: 'Ada',
      email: 'a@example.com',
      password: 'secret',
    });
    expect(mockedRequest.post).toHaveBeenCalledWith('/api/auth/requestPasswordReset', {
      email: 'a@example.com',
    });
    expect(mockedRequest.post).toHaveBeenCalledWith('/api/auth/resetPassword', {
      userId: 'user-1',
      token: 'token',
      password: 'secret',
    });
    expect(mockedRequest.post).toHaveBeenCalledWith('/api/user/verify', {
      email: 'a@example.com',
      token: 'token',
    });
    expect(mockedRequest.post).toHaveBeenCalledWith('/api/user/verify/resend', {
      email: 'a@example.com',
    });
    expect(mockedRequest.post).toHaveBeenCalledWith('/api/user/plugins', { plugins: ['plugin-1'] });
    expect(mockedRequest.put).toHaveBeenCalledWith('/api/keys', {
      name: 'openai',
      value: 'sk-test',
    });
  });

  it('handles message reads and updates, including local new conversations', async () => {
    const messages = [{ messageId: 'message-1', text: 'hello' }];
    mockedRequest.get.mockResolvedValue({ data: messages });
    mockedRequest.put.mockResolvedValue({ ok: true });

    await expect(service.getMessagesByConvoId('new', '')).resolves.toEqual([]);
    expect(mockedRequest.get).not.toHaveBeenCalled();

    await expect(service.getMessagesByConvoId('convo-1', 'share-token')).resolves.toEqual(messages);
    expect(mockedRequest.get).toHaveBeenCalledWith('/api/v1/workstation/messages/convo-1', {
      headers: { 'share-token': 'share-token' },
    });

    await service.updateMessage({
      conversationId: 'convo-1',
      messageId: 'message-1',
      text: 'updated',
    });
    await service.updateMessageContent({
      conversationId: 'convo-1',
      messageId: 'message-1',
      index: 2,
      text: 'chunk',
    });

    expect(mockedRequest.put).toHaveBeenCalledWith('/api/v1/workstation/messages/convo-1/message-1', {
      text: 'updated',
    });
    expect(mockedRequest.put).toHaveBeenCalledWith('/api/v1/workstation/messages/convo-1/message-1', {
      text: 'chunk',
      index: 2,
    });
    expect(() =>
      service.updateMessage({ conversationId: '', messageId: 'message-1', text: 'updated' }),
    ).toThrow('conversationId is required');
    expect(() => service.updateUserKey({ name: 'openai', value: '' })).toThrow('value is required');
  });

  it('maps workstation user responses to the frontend user shape', async () => {
    mockedRequest.get.mockResolvedValue({
      data: {
        user_id: 'user-1',
        user_name: 'ada',
        create_time: '2026-01-01',
        update_time: '2026-01-02',
        role: 'USER',
      },
    });

    await expect(service.getUser()).resolves.toMatchObject({
      _id: 'user-1',
      id: 'user-1',
      name: 'ada',
      username: 'ada',
      email: 'ada',
      role: 'USER',
      provider: 'local',
      createdAt: '2026-01-01',
      updatedAt: '2026-01-02',
    });
    expect(mockedRequest.get).toHaveBeenCalledWith('/api/v1/user/info');
  });

  it('returns local config defaults without making disabled config requests', async () => {
    await expect(service.getSearchEnabled()).resolves.toBe(true);
    await expect(service.getUserBalance()).resolves.toBe('');
    await expect(service.userKeyQuery('openai')).resolves.toEqual({ expiresAt: null });
    await expect(service.getAvailablePlugins()).resolves.toEqual([]);
    await expect(service.getStartupConfig()).resolves.toMatchObject({
      appTitle: 'LibreChat',
      registrationEnabled: true,
      interface: { agents: true, sidePanel: true },
      ldap: { enabled: false },
    });
    await expect(service.getAIEndpoints()).resolves.toMatchObject({
      Deepseek: { type: 'custom', modelDisplayLabel: 'Deepseek' },
    });
    await expect(service.getModels()).resolves.toEqual({
      Deepseek: ['deepseek-chat', 'deepseek-coder', 'deepseek-reasoner'],
    });
    await expect(service.getToolCalls({} as never)).resolves.toEqual([]);
    await expect(service.getFiles()).resolves.toEqual([]);
    await expect(service.getFileConfig()).resolves.toEqual({});
    await expect(service.deleteFiles({ files: [] })).resolves.toEqual({ message: '', result: {} });

    expect(mockedRequest.get).not.toHaveBeenCalled();
  });

  it('wraps assistant and assistant-tool endpoints', async () => {
    mockedRequest.get.mockResolvedValue({ ok: true });
    mockedRequest.post.mockResolvedValue({ ok: true });
    mockedRequest.patch.mockResolvedValue({ ok: true });
    mockedRequest.delete.mockResolvedValue({ ok: true });

    await service.createAssistant({ version: 2, name: 'helper', model: 'gpt-4' } as never);
    await service.getAssistantById({
      endpoint: EModelEndpoint.assistants,
      assistant_id: 'asst-1',
      version: 2,
    });
    await service.updateAssistant({ assistant_id: 'asst-1', version: 2, data: { name: 'new' } });
    await service.deleteAssistant({
      assistant_id: 'asst-1',
      model: 'gpt-4',
      endpoint: EModelEndpoint.assistants,
      version: 2,
    });
    await service.listAssistants({ limit: 20 } as never, 2);
    await service.getAssistantDocs({ endpoint: 'not-assistants', version: 2 });
    await service.getAssistantDocs({ endpoint: EModelEndpoint.assistants, version: 2 });
    await service.getAvailableTools(EModelEndpoint.assistants, 2);
    await service.getAvailableTools(EModelEndpoint.agents);
    await service.getVerifyAgentToolAuth({ toolId: 'calculator' } as never);
    await service.callTool({ toolId: 'calculator', toolParams: { expression: '1+1' } } as never);
    await service.updateAction({
      assistant_id: 'asst-1',
      version: 2,
      action_id: 'action-1',
      metadata: { name: 'Action' },
    } as never);
    await service.getActions();
    await service.deleteAction({
      assistant_id: 'asst-1',
      action_id: 'action-1',
      model: 'gpt-4',
      endpoint: EModelEndpoint.assistants,
      version: 2,
    });

    expect(mockedRequest.post).toHaveBeenCalledWith('/api/assistants/v2', {
      name: 'helper',
      model: 'gpt-4',
    });
    expect(mockedRequest.get).toHaveBeenCalledWith('/api/assistants/v2/asst-1?endpoint=assistants');
    expect(mockedRequest.patch).toHaveBeenCalledWith('/api/assistants/v2/asst-1', {
      name: 'new',
    });
    expect(mockedRequest.delete).toHaveBeenCalledWith(
      '/api/assistants/v2/asst-1?model=gpt-4&endpoint=assistants',
    );
    expect(mockedRequest.get).toHaveBeenCalledWith('/api/assistants/v2?limit=20');
    expect(mockedRequest.get).toHaveBeenCalledWith(
      '/api/assistants/v2/documents?endpoint=assistants',
    );
    expect(mockedRequest.get).toHaveBeenCalledWith('/api/assistants/v2/tools?endpoint=assistants');
    expect(mockedRequest.get).toHaveBeenCalledWith('/api/agents/tools');
    expect(mockedRequest.get).toHaveBeenCalledWith('/api/agents/tools/calculator/auth');
    expect(mockedRequest.post).toHaveBeenCalledWith('/api/agents/tools/calculator/call', {
      expression: '1+1',
    });
    expect(mockedRequest.post).toHaveBeenCalledWith('/api/assistants/v2/actions/asst-1', {
      action_id: 'action-1',
      metadata: { name: 'Action' },
    });
    expect(mockedRequest.get).toHaveBeenCalledWith('/api/agents/actions');
    expect(mockedRequest.delete).toHaveBeenCalledWith(
      '/api/assistants/v2/actions/asst-1/action-1/gpt-4?endpoint=assistants',
    );
  });

  it('wraps agent endpoints', async () => {
    mockedRequest.get.mockResolvedValue({ ok: true });
    mockedRequest.post.mockResolvedValue({ ok: true });
    mockedRequest.patch.mockResolvedValue({ ok: true });
    mockedRequest.delete.mockResolvedValue({ ok: true });

    await service.createAgent({ name: 'agent' } as never);
    await service.getAgentById({ agent_id: 'agent-1' });
    await service.updateAgent({ agent_id: 'agent-1', data: { name: 'new' } });
    await service.duplicateAgent({ agent_id: 'agent-1' });
    await service.deleteAgent({ agent_id: 'agent-1' });
    await service.listAgents({ limit: 20 } as never);
    await service.getAvailableAgentTools();
    await service.updateAgentAction({
      agent_id: 'agent-1',
      action_id: 'action-1',
      metadata: { name: 'Action' },
    } as never);
    await service.deleteAgentAction({ agent_id: 'agent-1', action_id: 'action-1' });

    expect(mockedRequest.post).toHaveBeenCalledWith('/api/agents', { name: 'agent' });
    expect(mockedRequest.get).toHaveBeenCalledWith('/api/agents/agent-1');
    expect(mockedRequest.patch).toHaveBeenCalledWith('/api/agents/agent-1', { name: 'new' });
    expect(mockedRequest.post).toHaveBeenCalledWith('/api/agents/agent-1/duplicate');
    expect(mockedRequest.delete).toHaveBeenCalledWith('/api/agents/agent-1');
    expect(mockedRequest.get).toHaveBeenCalledWith('/api/agents?limit=20');
    expect(mockedRequest.get).toHaveBeenCalledWith('/api/agents/tools');
    expect(mockedRequest.post).toHaveBeenCalledWith('/api/agents/actions/agent-1', {
      action_id: 'action-1',
      metadata: { name: 'Action' },
    });
    expect(mockedRequest.delete).toHaveBeenCalledWith('/api/agents/actions/agent-1/action-1');
  });

  it('normalizes image and file uploads and uses linsight upload endpoints when enabled', async () => {
    const formData = new FormData();
    formData.set('file_id', 'local-file-id');
    const controller = new AbortController();
    mockedRequest.postMultiPart.mockResolvedValue({
      data: { file_name: 'folder%2Fimage.png' },
    });

    await expect(service.uploadImage(formData, controller.signal)).resolves.toMatchObject({
      temp_file_id: 'local-file-id',
      type: 'image',
      filename: 'folder/image.png',
    });
    await expect(service.uploadFile(formData)).resolves.toMatchObject({
      temp_file_id: 'local-file-id',
      filename: 'folder/image.png',
    });
    expect(mockedRequest.postMultiPart).toHaveBeenCalledWith(
      '/api/v1/workstation/files',
      formData,
      { signal: controller.signal },
    );
    expect(mockedRequest.postMultiPart).toHaveBeenCalledWith(
      '/api/v1/workstation/files',
      formData,
      undefined,
    );

    window.isLinsight = true;
    await service.uploadAgentAvatar({ agent_id: 'agent-1', formData } as never);
    await service.uploadAssistantAvatar({
      assistant_id: 'asst-1',
      endpoint: EModelEndpoint.assistants,
      model: 'gpt-4',
      version: 2,
      formData,
    } as never);

    expect(mockedRequest.postMultiPart).toHaveBeenCalledWith(
      '/api/v1/linsight/workbench/upload-file/agents/agent-1/avatar',
      formData,
    );
    expect(mockedRequest.postMultiPart).toHaveBeenCalledWith(
      '/api/v1/linsight/workbench/upload-file/assistants/asst-1/avatar?model=gpt-4&endpoint=assistants',
      formData,
    );
  });

  it('wraps file download, speech, and import endpoints', async () => {
    const formData = new FormData();
    mockedRequest.getResponse.mockResolvedValue({ data: 'blob' } as never);
    mockedRequest.postMultiPart.mockResolvedValue({ text: 'hello' });
    mockedRequest.postTTS.mockResolvedValue(new ArrayBuffer(2));
    mockedRequest.get.mockResolvedValue({ voices: [] });

    await service.importConversationsFile(formData);
    await service.uploadAvatar(formData);
    await service.getFileDownload('user-1', 'file-1');
    await service.getCodeOutputDownload('/download/output');
    await service.speechToText(formData);
    await service.textToSpeech(formData);
    await service.getVoices();
    await service.getCustomConfigSpeech();

    expect(mockedRequest.postMultiPart).toHaveBeenCalledWith('/api/convos/import', formData);
    expect(mockedRequest.postMultiPart).toHaveBeenCalledWith(
      '/api/v1/workstation/files/avatar',
      formData,
    );
    expect(mockedRequest.getResponse).toHaveBeenCalledWith('/api/files/download/user-1/file-1', {
      responseType: 'blob',
      headers: { Accept: 'application/octet-stream' },
    });
    expect(mockedRequest.getResponse).toHaveBeenCalledWith('/download/output', {
      responseType: 'blob',
      headers: { Accept: 'application/octet-stream' },
    });
    expect(mockedRequest.postMultiPart).toHaveBeenCalledWith('/api/files/speech/stt', formData);
    expect(mockedRequest.postTTS).toHaveBeenCalledWith('/api/files/speech/tts/manual', formData);
    expect(mockedRequest.get).toHaveBeenCalledWith('/api/files/speech/tts/voices');
    expect(mockedRequest.get).toHaveBeenCalledWith('/api/files/speech/config/get');
  });

  it('maps conversation list responses and wraps conversation endpoints', async () => {
    mockedRequest.get.mockResolvedValue({
      data: [
        {
          chat_id: 'chat-1',
          create_time: '2026-01-01',
          flow_name: 'Flow',
          flow_id: 'flow-1',
          flow_type: 'workflow',
          user_id: 'user-1',
        },
      ],
    });
    mockedRequest.post.mockResolvedValue({ data: { title: 'Generated' } });
    mockedRequest.delete.mockResolvedValue({ ok: true });

    await service.duplicateConversation({ conversationId: 'chat-1' } as never);
    await service.forkConversation({ conversationId: 'chat-1' } as never);
    await service.deleteConversation({ conversationId: 'chat-1' } as never);
    await service.clearAllConversations();
    await expect(service.listConversations({ pageNumber: '2', tags: ['a', 'b'] })).resolves.toEqual({
      conversations: [
        expect.objectContaining({
          conversationId: 'chat-1',
          title: 'Flow',
          flowId: 'flow-1',
          flowType: 'workflow',
        }),
      ],
      pageNumber: '2',
      pageSize: 40,
      pages: '2',
    });
    await service.listConversationsByQuery({ pageNumber: '3', searchQuery: 'hello' });
    await service.listConversationsByQuery({ pageNumber: '3', searchQuery: '' });
    await service.searchConversations('hello', '4');
    await service.getConversations('5');
    await service.getConversationById('chat-1');
    await service.updateConversation({
      conversationId: 'chat-1',
      flowType: 'workflow',
      title: 'Renamed',
    } as never);
    await service.archiveConversation({ conversationId: 'chat-1', isArchived: true } as never);
    await expect(service.genTitle({ conversationId: 'chat-1' } as never)).resolves.toEqual({
      title: 'Generated',
    });

    expect(mockedRequest.post).toHaveBeenCalledWith('/api/v1/chat/conversation/copy', {
      conversationId: 'chat-1',
    });
    expect(mockedRequest.post).toHaveBeenCalledWith('/api/convos/fork', {
      conversationId: 'chat-1',
    });
    expect(mockedRequest.delete).toHaveBeenCalledWith('/api/v1/chat/chat-1');
    expect(mockedRequest.post).toHaveBeenCalledWith('/api/v1/chat/', { arg: {} });
    expect(mockedRequest.get).toHaveBeenCalledWith('/api/v1/chat/list?page=2&limit=40&tags=a&tags=b');
    expect(mockedRequest.get).toHaveBeenCalledWith('/api/search?q=hello&pageNumber=3');
    expect(mockedRequest.get).toHaveBeenCalledWith('/api/v1/chat/list?page=3&limit=40');
    expect(mockedRequest.get).toHaveBeenCalledWith('/api/search?q=hello&pageNumber=4');
    expect(mockedRequest.get).toHaveBeenCalledWith('/api/v1/chat/list?page=5&limit=40');
    expect(mockedRequest.post).toHaveBeenCalledWith('/api/v1/chat/conversation/rename', {
      conversationId: 'chat-1',
      flow_type: 'workflow',
      name: 'Renamed',
    });
    expect(mockedRequest.post).toHaveBeenCalledWith('/api/v1/chat/conversation/rename', {
      arg: { conversationId: 'chat-1', isArchived: true },
    });
    expect(mockedRequest.post).toHaveBeenCalledWith('/api/v1/workstation/gen_title', {
      conversationId: 'chat-1',
    });
  });

  it('wraps prompt and category endpoints', async () => {
    mockedRequest.get.mockResolvedValue({ ok: true });
    mockedRequest.post.mockResolvedValue({ ok: true });
    mockedRequest.patch.mockResolvedValue({ ok: true });
    mockedRequest.delete.mockResolvedValue({ ok: true });

    await service.getPrompt('prompt-1');
    await service.getPrompts({ category: 'dev', search: 'lint' } as never);
    await service.getAllPromptGroups();
    await service.getPromptGroups({ category: 'dev' } as never);
    await service.getPromptGroup('group-1');
    await service.createPrompt({ prompt: 'hello' } as never);
    await service.updatePromptGroup({ id: 'group-1', payload: { name: 'Group' } } as never);
    await service.deletePrompt({ _id: 'prompt-1', groupId: 'group-1' });
    await service.makePromptProduction('prompt-1');
    await service.updatePromptLabels({ id: 'prompt-1', payload: { labels: ['a'] } } as never);
    await service.deletePromptGroup('group-1');
    await service.getCategories();
    await service.getRandomPrompts({ limit: 5, skip: 10 });

    expect(mockedRequest.get).toHaveBeenCalledWith('/api/prompts/prompt-1');
    expect(mockedRequest.get).toHaveBeenCalledWith('/api/prompts?category=dev&search=lint');
    expect(mockedRequest.get).toHaveBeenCalledWith('/api/prompts/all');
    expect(mockedRequest.get).toHaveBeenCalledWith('/api/prompts/groups?category=dev');
    expect(mockedRequest.get).toHaveBeenCalledWith('/api/prompts/groups/group-1');
    expect(mockedRequest.post).toHaveBeenCalledWith('/api/prompts', { prompt: 'hello' });
    expect(mockedRequest.patch).toHaveBeenCalledWith('/api/prompts/groups/group-1', {
      name: 'Group',
    });
    expect(mockedRequest.delete).toHaveBeenCalledWith('/api/prompts/prompt-1?groupId=group-1');
    expect(mockedRequest.patch).toHaveBeenCalledWith('/api/prompts/prompt-1/tags/production');
    expect(mockedRequest.patch).toHaveBeenCalledWith('/api/prompts/prompt-1/labels', {
      labels: ['a'],
    });
    expect(mockedRequest.delete).toHaveBeenCalledWith('/api/prompts/groups/group-1');
    expect(mockedRequest.get).toHaveBeenCalledWith('/api/categories');
    expect(mockedRequest.get).toHaveBeenCalledWith('/api/prompts/random?limit=5&skip=10');
  });
});

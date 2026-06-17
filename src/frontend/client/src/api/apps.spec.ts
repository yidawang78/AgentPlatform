import request from './request';
import {
  addToFrequentlyUsed,
  copyTrackingApi,
  disLikeCommentApi,
  getAllLabelsApi,
  getAppsApi,
  getAssistantDetailApi,
  getBysConfigApi,
  getChatHistoryApi,
  getChatOnlineApi,
  getDeleteFlowApi,
  getFlowApi,
  getFrequently,
  getHomeLabelApi,
  getSourceChunksApi,
  getUncategorized,
  getVariablesApi,
  likeChatApi,
  postBuildInit,
  removeFromFrequentlyUsed,
  splitWordApi,
  updateHomeLabelApi,
  uploadChatFile,
  uploadFile,
  uploadFileWithProgress,
  uploadLibFile,
} from './apps';

jest.mock('./request', () => ({
  __esModule: true,
  default: {
    get: jest.fn(),
    post: jest.fn(),
    delete: jest.fn(),
  },
}));

const mockedRequest = request as jest.Mocked<typeof request>;

describe('apps api helpers', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    jest.spyOn(console, 'log').mockImplementation();
    jest.spyOn(console, 'error').mockImplementation();
  });

  afterEach(() => {
    jest.restoreAllMocks();
  });

  it('wraps basic config, tag, flow, assistant, and feedback endpoints', async () => {
    mockedRequest.get.mockResolvedValue({ data: { flow_name: 'Deleted Flow' } });
    mockedRequest.post.mockResolvedValue({ ok: true });
    mockedRequest.delete.mockResolvedValue({ ok: true });

    await getBysConfigApi();
    await getAllLabelsApi();
    await getHomeLabelApi();
    await updateHomeLabelApi(['tag-1']);
    await getFlowApi('flow-1', 'v2', 'share-token');
    await expect(getDeleteFlowApi('chat-1')).resolves.toMatchObject({
      data: { flow_name: 'Deleted Flow', name: 'Deleted Flow' },
    });
    await getAssistantDetailApi('assistant-1', 'share-token');
    await likeChatApi('message-1', true);
    await copyTrackingApi('message-1');
    await disLikeCommentApi('message-1', 'needs work');
    await splitWordApi('ignored', 'message-1');

    expect(mockedRequest.get).toHaveBeenCalledWith('/api/v1/env');
    expect(mockedRequest.get).toHaveBeenCalledWith('/api/v1/tag');
    expect(mockedRequest.get).toHaveBeenCalledWith('/api/v1/tag/home');
    expect(mockedRequest.post).toHaveBeenCalledWith('/api/v1/tag/home', { tag_ids: ['tag-1'] });
    expect(mockedRequest.get).toHaveBeenCalledWith('/api/v2/flows/flow-1', {
      headers: { 'share-token': 'share-token' },
    });
    expect(mockedRequest.get).toHaveBeenCalledWith('/api/v1/chat/info?chat_id=chat-1');
    expect(mockedRequest.get).toHaveBeenCalledWith('/api/v1/assistant/info/assistant-1', {
      headers: { 'share-token': 'share-token' },
    });
    expect(mockedRequest.post).toHaveBeenCalledWith('/api/v1/liked', {
      message_id: 'message-1',
      liked: true,
    });
    expect(mockedRequest.post).toHaveBeenCalledWith('/api/v1/chat/copied', {
      message_id: 'message-1',
    });
    expect(mockedRequest.post).toHaveBeenCalledWith('/api/v1/chat/comment', {
      message_id: 'message-1',
      comment: 'needs work',
    });
    expect(mockedRequest.get).toHaveBeenCalledWith('/api/v1/qa/keyword?message_id=message-1');
  });

  it('filters and normalizes chat history for flow and skill chats', async () => {
    mockedRequest.get.mockResolvedValueOnce({
      status_code: 500,
      data: [],
    });
    await expect(
      getChatHistoryApi({ flowId: 'flow-1', chatId: 'chat-1', flowType: '10' }),
    ).resolves.toEqual([]);

    mockedRequest.get.mockResolvedValueOnce({
      status_code: 200,
      data: [
        {
          id: 1,
          category: 'question',
          message: '{"query":"hello","reasoning_content":"why"}',
          files: JSON.stringify([{ name: 'doc.txt', path: '/doc.txt' }]),
          is_bot: false,
          intermediate_steps: 'thinking',
        },
        { id: 2, category: 'ignored', message: 'skip', files: '[]', is_bot: true },
      ],
    });

    await expect(
      getChatHistoryApi({
        flowId: 'flow-1',
        chatId: 'chat-1',
        flowType: '10',
        id: 99,
        shareToken: 'share-token',
      }),
    ).resolves.toEqual([
      expect.objectContaining({
        id: 1,
        category: 'question',
        chatKey: 'query',
        isSend: true,
        thought: 'thinking',
        reasoning_log: 'why',
        files: [{ file_name: 'doc.txt', file_url: '/doc.txt' }],
        noAccess: true,
      }),
    ]);

    mockedRequest.get.mockResolvedValueOnce({
      status_code: 200,
      data: [{ id: 3, category: 'answer', message: 'plain', files: '', is_bot: true }],
    });

    await expect(
      getChatHistoryApi({ flowId: 'flow-1', chatId: 'chat-1', flowType: '5' }),
    ).resolves.toEqual([
      expect.objectContaining({
        id: 3,
        category: 'answer',
        chatKey: 'input',
        message: 'plain',
      }),
    ]);
  });

  it('groups source chunks by file and sorts files and chunks by score', async () => {
    mockedRequest.post.mockResolvedValue({
      data: [
        {
          file_id: 'file-1',
          source: 'a.pdf',
          source_url: '/a.pdf',
          original_url: '/a-origin.pdf',
          parse_type: 'uns',
          chunk_bboxes: [[1]],
          score: 0.2,
        },
        {
          file_id: 'file-1',
          source: 'a.pdf',
          source_url: '/a.pdf',
          original_url: '/a-origin.pdf',
          parse_type: 'uns',
          chunk_bboxes: [[2]],
          score: 0.9,
        },
        {
          file_id: 'file-2',
          source: 'b.docx',
          source_url: '/b.docx',
          original_url: '/b-origin.docx',
          parse_type: 'etl4lm',
          chunk_bboxes: null,
          score: 0.5,
        },
      ],
    });

    await expect(getSourceChunksApi('chat-1', 1, 'hello')).resolves.toEqual([
      expect.objectContaining({
        id: 'file-1',
        fileName: 'a.pdf',
        suffix: 'pdf',
        fileUrl: '/a.pdf',
        score: 0.9,
        chunks: [
          { box: [[2]], score: 0.9 },
          { box: [[1]], score: 0.2 },
        ],
      }),
      expect.objectContaining({
        id: 'file-2',
        fileName: 'b.docx',
        isNew: true,
        fileUrl: '/b.docx',
        score: 0.5,
      }),
    ]);
    expect(mockedRequest.post).toHaveBeenCalledWith('/api/v1/qa/chunk', {
      chat_id: 'chat-1',
      message_id: 1,
      keys: 'hello',
    });
  });

  it('uploads files and reports progress', async () => {
    const callback = jest.fn();
    const file = new File(['hello'], 'hello.txt', { type: 'text/plain' });
    mockedRequest.post.mockImplementation(async (_url, _data, config: any) => {
      config?.onUploadProgress?.({ loaded: 50, total: 100 });
      return { data: { file_id: 'file-1' } };
    });

    await uploadChatFile('v1', file, callback);
    await uploadFile(file, 'knowledge-1');
    await uploadLibFile('data', { config: true }, 'icon', '');
    await expect(uploadFileWithProgress(file, callback, 'knowledge', '')).resolves.toEqual({
      file_id: 'file-1',
    });

    expect(mockedRequest.post).toHaveBeenCalledWith(
      '/api/v1/knowledge/upload',
      expect.any(FormData),
      expect.objectContaining({
        headers: { 'Content-Type': 'multipart/form-data' },
        onUploadProgress: expect.any(Function),
      }),
    );
    expect(mockedRequest.post).toHaveBeenCalledWith('/api/v1/upload/knowledge-1', expect.any(FormData));
    expect(mockedRequest.post).toHaveBeenCalledWith('/api/v1/upload/icon', 'data', { config: true });
    expect(callback).toHaveBeenCalledWith(50);
    expect(callback).toHaveBeenCalledWith(100);
  });

  it('wraps build, variable, frequently used, app list, and online chat endpoints', async () => {
    mockedRequest.post.mockResolvedValue({ ok: true });
    mockedRequest.delete.mockResolvedValue({ ok: true });
    mockedRequest.get.mockResolvedValueOnce({
      data: [
        {
          id: 1,
          variable_name: 'topic',
          value_type: 1,
          node_id: 'node-1',
          is_option: 1,
          value: 120,
        },
        {
          id: 2,
          variable_name: 'choice',
          value_type: 2,
          node_id: 'node-2',
          is_option: 0,
          value: 'a,b',
        },
      ],
    });

    await postBuildInit({ flow: { id: 'flow-1', name: 'Flow' }, versionId: 2 });
    await postBuildInit({ flow: { id: 'flow-1', name: 'Flow' }, chatId: 'chat-1' });
    await expect(getVariablesApi({ flow_id: 'flow-1' })).resolves.toEqual([
      expect.objectContaining({
        id: 1,
        name: 'topic',
        type: 'text',
        required: true,
        maxLength: 120,
      }),
      expect.objectContaining({
        id: 2,
        name: 'choice',
        type: 'select',
        required: false,
        options: [
          { key: 0, value: 'a' },
          { key: 1, value: 'b' },
        ],
      }),
    ]);

    await getFrequently(1, 8);
    await addToFrequentlyUsed('skill', 'flow-1');
    await removeFromFrequentlyUsed('user-1', 'skill', 'flow-1');
    await getUncategorized();

    mockedRequest.get.mockResolvedValueOnce({
      data: {
        data: [
          { id: 'assistant-1', flow_type: 5 },
          { id: 'flow-1', flow_type: 10, version_list: [{ id: 1 }] },
        ],
      },
      total: 2,
    });
    await expect(
      getAppsApi({ page: 2, pageSize: 4, keyword: 'demo', tag_id: 3, type: 'assistant' }),
    ).resolves.toEqual({
      data: [
        { id: 'assistant-1', flow_type: 5, version_list: [] },
        { id: 'flow-1', flow_type: 10, version_list: [{ id: 1 }] },
      ],
      total: 2,
    });

    await getChatOnlineApi(1, 'demo', 3, 12);
    await getChatOnlineApi(1, 'demo', -1);

    expect(mockedRequest.post).toHaveBeenCalledWith('/api/v1/build/init/flow-1?version_id=2', {
      id: 'flow-1',
      name: 'Flow',
    });
    expect(mockedRequest.post).toHaveBeenCalledWith('/api/v1/build/init/flow-1', {
      chat_id: 'chat-1',
    });
    expect(mockedRequest.get).toHaveBeenCalledWith('/api/v1/variable/list', {
      params: { flow_id: 'flow-1' },
    });
    expect(mockedRequest.get).toHaveBeenCalledWith('/api/v1/workstation/app/frequently_used', {
      params: { page: 1, limit: 8 },
    });
    expect(mockedRequest.post).toHaveBeenCalledWith(
      '/api/v1/workstation/app/frequently_used',
      { user_link_type: 'skill', type_detail: 'flow-1' },
      { showError: true },
    );
    expect(mockedRequest.delete).toHaveBeenCalledWith(
      '/api/v1/workstation/app/frequently_used?user_id=user-1&user_link_type=skill&type_detail=flow-1',
    );
    expect(mockedRequest.get).toHaveBeenCalledWith('/api/v1/workstation/app/uncategorized', {
      params: { page: 1, limit: 8 },
    });
    expect(mockedRequest.get).toHaveBeenCalledWith(
      '/api/v1/workflow/list?page_num=2&page_size=4&name=demo&tag_id=3&flow_type=5',
    );
    expect(mockedRequest.get).toHaveBeenCalledWith('/api/v1/chat/online', {
      params: { page: 1, keyword: 'demo', limit: 12, tag_id: 3 },
    });
    expect(mockedRequest.get).toHaveBeenCalledWith('/api/v1/chat/online', {
      params: { page: 1, keyword: 'demo', limit: 8 },
    });
  });
});

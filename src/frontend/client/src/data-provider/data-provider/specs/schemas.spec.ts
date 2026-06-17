import {
  agentsSchema,
  anthropicSchema,
  anthropicSettings,
  assistantSchema,
  chatGPTBrowserSchema,
  compactAgentsSchema,
  compactAssistantSchema,
  compactChatGPTSchema,
  compactGoogleSchema,
  compactPluginsSchema,
  coerceNumber,
  EAgent,
  EModelEndpoint,
  getModelKey,
  getSettingsKeys,
  gptPluginsSchema,
  ImageDetail,
  ImageVisionTool,
  isAgentsEndpoint,
  isAssistantsEndpoint,
  isImageVisionTool,
  isParamEndpoint,
  openAISchema,
  removeNullishValues,
  tAgentOptionsSchema,
  tMessageSchema,
} from '../src/schemas';

const baseConversation = {
  conversationId: 'convo-1',
  endpoint: EModelEndpoint.openAI,
  createdAt: '2026-01-01T00:00:00.000Z',
  updatedAt: '2026-01-01T00:00:00.000Z',
  text: '',
};

describe('data-provider schemas', () => {
  it('derives model and settings keys for bedrock and non-bedrock endpoints', () => {
    expect(getModelKey(EModelEndpoint.bedrock, 'anthropic.claude-3-sonnet')).toBe('anthropic');
    expect(getModelKey(EModelEndpoint.bedrock, 'us.meta.llama3')).toBe('meta');
    expect(getModelKey(EModelEndpoint.openAI, 'gpt-4o')).toBe('gpt-4o');
    expect(getSettingsKeys(EModelEndpoint.bedrock, 'amazon.titan')).toEqual([
      'bedrock-amazon',
      'bedrock',
    ]);
  });

  it('classifies assistant, agent and parameterized endpoints', () => {
    expect(isAssistantsEndpoint(EModelEndpoint.assistants)).toBe(true);
    expect(isAssistantsEndpoint(EModelEndpoint.azureAssistants)).toBe(true);
    expect(isAssistantsEndpoint('')).toBe(false);
    expect(isAssistantsEndpoint(null)).toBe(false);
    expect(isAgentsEndpoint(EModelEndpoint.agents)).toBe(true);
    expect(isAgentsEndpoint(EModelEndpoint.openAI as any)).toBe(false);
    expect(isParamEndpoint(EModelEndpoint.openAI)).toBe(true);
    expect(isParamEndpoint('deployment-1', EModelEndpoint.azureOpenAI)).toBe(true);
    expect(isParamEndpoint('legacy')).toBe(false);
  });

  it('recognizes image vision tools', () => {
    expect(isImageVisionTool(ImageVisionTool)).toBe(true);
    expect(
      isImageVisionTool({
        type: 'function',
        function: { name: 'other', arguments: '{}' },
      } as any),
    ).toBe(false);
    expect(isImageVisionTool({ type: 'code_interpreter' } as any)).toBe(false);
  });

  it('coerces numeric fields and removes nullish values', () => {
    expect(coerceNumber.parse(' 42.5 ')).toBe(42.5);
    expect(coerceNumber.parse('')).toBeUndefined();
    expect(coerceNumber.parse(7)).toBe(7);
    expect(removeNullishValues({ a: 1, b: null, c: undefined, d: '', e: 'x' }, true)).toEqual({
      a: 1,
      e: 'x',
    });
  });

  it('applies defaults in message and agent option schemas', () => {
    const message = tMessageSchema.parse({
      messageId: 'm1',
      conversationId: null,
      parentMessageId: null,
      responseMessageId: null,
      text: 'hello',
      isCreatedByUser: true,
    });
    expect(message.title).toBe('New Chat');
    expect(message.createdAt).toEqual(expect.any(String));
    expect(tAgentOptionsSchema.parse({ model: 'gpt-4' })).toEqual({
      agent: EAgent.functions,
      skipCompletion: true,
      model: 'gpt-4',
      temperature: 0,
    });
  });

  it('normalizes legacy browser and plugin schemas', () => {
    expect(chatGPTBrowserSchema.parse({ ...baseConversation, model: null })).toEqual({
      model: 'text-davinci-002-render-sha',
    });
    expect(chatGPTBrowserSchema.parse({ bad: true })).toEqual({
      model: 'text-davinci-002-render-sha',
    });

    const plugin = gptPluginsSchema.parse({
      ...baseConversation,
      model: null,
      modelLabel: 'GPT Label',
      title: 'Plugin',
    } as any);
    expect(plugin).toMatchObject({
      model: 'gpt-3.5-turbo',
      chatGptLabel: 'GPT Label',
      promptPrefix: null,
      temperature: 0.8,
      tools: [],
    });
    expect(plugin.modelLabel).toBeNull();

    expect(gptPluginsSchema.parse({ bad: true })).toMatchObject({
      model: 'gpt-3.5-turbo',
      chatGptLabel: null,
    });
  });

  it('normalizes assistant and agent endpoint schemas', () => {
    expect(
      assistantSchema.parse({
        ...baseConversation,
        model: null,
        assistant_id: null,
        instructions: null,
        append_current_datetime: undefined,
      } as any),
    ).toMatchObject({
      model: 'gpt-4o-mini',
      assistant_id: undefined,
      instructions: undefined,
      promptPrefix: null,
      append_current_datetime: false,
    });
    expect(assistantSchema.parse({ bad: true })).toMatchObject({
      model: 'gpt-4o-mini',
      promptPrefix: null,
    });

    expect(
      agentsSchema.parse({
        ...baseConversation,
        model: null,
        modelLabel: null,
        resendFiles: false,
        imageDetail: undefined,
      } as any),
    ).toMatchObject({
      model: 'gpt-3.5-turbo-test',
      modelLabel: null,
      resendFiles: false,
      imageDetail: ImageDetail.auto,
    });
    expect(agentsSchema.parse({ bad: true })).toMatchObject({
      model: 'gpt-3.5-turbo-test',
      modelLabel: null,
      imageDetail: ImageDetail.auto,
    });
  });

  it('compacts endpoint schemas by removing default and empty fields', () => {
    expect(
      compactGoogleSchema.parse({
        ...baseConversation,
        endpoint: EModelEndpoint.google,
        model: 'gemini',
        temperature: 1,
        maxOutputTokens: 8192,
        topP: 0.95,
        topK: 40,
        promptPrefix: null,
      } as any),
    ).toEqual({ model: 'gemini' });

    expect(
      compactPluginsSchema.parse({
        ...baseConversation,
        endpoint: EModelEndpoint.gptPlugins,
        model: 'gpt-3.5-turbo',
        modelLabel: null,
        chatGptLabel: null,
        promptPrefix: null,
        temperature: 0.8,
        top_p: 1,
        presence_penalty: 0,
        frequency_penalty: 0,
        tools: [],
        agentOptions: {
          agent: EAgent.functions,
          skipCompletion: true,
          model: 'gpt-3.5-turbo',
          temperature: 0,
        },
      } as any),
    ).toEqual({ model: 'gpt-3.5-turbo' });

    expect(compactAssistantSchema.parse({ bad: true })).toEqual({});
    expect(compactChatGPTSchema.parse({ bad: true })).toEqual({});
    expect(compactAgentsSchema.parse({ bad: true })).toEqual({});
  });

  it('keeps non-null endpoint settings and clamps anthropic legacy output values', () => {
    expect(
      openAISchema.parse({
        ...baseConversation,
        model: 'gpt-4o',
        modelLabel: null,
        promptPrefix: null,
        top_p: 1,
      } as any),
    ).toEqual({ model: 'gpt-4o', top_p: 1 });
    expect(openAISchema.parse({ bad: true })).toEqual({});

    expect(
      anthropicSchema.parse({
        ...baseConversation,
        endpoint: EModelEndpoint.anthropic,
        model: 'claude',
        promptPrefix: null,
        topP: 0.7,
      } as any),
    ).toEqual({ model: 'claude', topP: 0.7 });

    expect(anthropicSettings.maxOutputTokens.reset('claude-3.5-sonnet')).toBe(8192);
    expect(anthropicSettings.maxOutputTokens.reset('claude-2')).toBe(4096);
    expect(anthropicSettings.maxOutputTokens.set(9000, 'claude-2')).toBe(4096);
    expect(anthropicSettings.maxOutputTokens.set(9000, 'claude-3.7-sonnet')).toBe(9000);
  });
});

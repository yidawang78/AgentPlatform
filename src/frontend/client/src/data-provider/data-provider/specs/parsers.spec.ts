import { z } from 'zod';
import {
  errorsToString,
  findLastSeparatorIndex,
  getEnabledEndpoints,
  getFirstDefinedValue,
  getNonEmptyValue,
  getResponseSender,
  orderEndpointsConfig,
  parseCompactConvo,
  parseConvo,
  parseTextParts,
  resolveHeaders,
} from '../src/parsers';
import { ContentTypes } from '../src/types/runs';
import { EModelEndpoint } from '../src/schemas';

describe('parser helpers', () => {
  const originalEnv = process.env;

  beforeEach(() => {
    process.env = { ...originalEnv };
  });

  afterEach(() => {
    process.env = originalEnv;
  });

  it('reads enabled endpoints from defaults or ENDPOINTS env ordering', () => {
    delete process.env.ENDPOINTS;
    expect(getEnabledEndpoints()).toEqual(
      expect.arrayContaining([EModelEndpoint.openAI, EModelEndpoint.agents]),
    );

    process.env.ENDPOINTS = ' customA, openAI, , google ';
    expect(getEnabledEndpoints()).toEqual(['customA', 'openAI', 'google']);
  });

  it('orders endpoint configs and keeps custom endpoints at the configured custom slot', () => {
    process.env.ENDPOINTS = 'google,custom,openAI';
    const ordered = orderEndpointsConfig({
      openAI: { modelDisplayLabel: 'OpenAI' },
      google: { modelDisplayLabel: 'Google' },
      anthropic: { modelDisplayLabel: 'Claude' },
      localModel: { modelDisplayLabel: 'Local' },
    } as never);

    expect(ordered).toEqual({
      google: { modelDisplayLabel: 'Google', order: 0 },
      openAI: { modelDisplayLabel: 'OpenAI', order: 2 },
      localModel: { modelDisplayLabel: 'Local', order: 1 },
    });
    expect(orderEndpointsConfig(null as never)).toEqual({});
  });

  it('formats zod issues and resolves headers from environment variables', () => {
    const schema = z.object({
      user: z.object({ email: z.string().email() }),
      count: z.number().min(2),
    });
    const result = schema.safeParse({ user: { email: 'bad' }, count: 1 });

    expect(result.success).toBe(false);
    if (!result.success) {
      expect(errorsToString(result.error.issues)).toContain('user.email: Invalid email');
      expect(errorsToString(result.error.issues)).toContain(
        'count: Number must be greater than or equal to 2',
      );
    }

    process.env.API_KEY = 'secret';
    expect(resolveHeaders({ Authorization: 'Bearer ${API_KEY}', Plain: 'value' })).toEqual({
      Authorization: 'Bearer secret',
      Plain: 'value',
    });
    expect(resolveHeaders(undefined)).toEqual({});
  });

  it('returns the first defined and first non-empty values', () => {
    expect(getFirstDefinedValue(['', 'first', 'second'])).toBe('first');
    expect(getFirstDefinedValue(['', ''])).toBeUndefined();
    expect(getNonEmptyValue([' ', '', 'first'])).toBe('first');
    expect(getNonEmptyValue([' ', ''])).toBeUndefined();
  });

  it('parses conversations and compact conversations with model overrides and errors', () => {
    expect(() =>
      parseConvo({
        endpoint: 'missing' as EModelEndpoint,
        conversation: {},
      }),
    ).toThrow('Unknown endpoint: missing');

    const convo = parseConvo({
      endpoint: EModelEndpoint.openAI,
      conversation: { model: 'gpt-3.5-turbo', temperature: 0.5 },
      possibleValues: { models: ['', 'gpt-4o'] },
    });
    expect(convo).toMatchObject({ model: 'gpt-4o', temperature: 0.5 });

    expect(() =>
      parseCompactConvo({
        conversation: {},
      }),
    ).toThrow('undefined endpoint: undefined');
    expect(() =>
      parseCompactConvo({
        endpoint: 'missing' as EModelEndpoint,
        conversation: {},
      }),
    ).toThrow('Unknown endpoint: missing');

    const compact = parseCompactConvo({
      endpoint: EModelEndpoint.assistants,
      conversation: { model: 'gpt-4', assistant_id: 'asst-1' },
      possibleValues: { models: ['gpt-4o'] },
    });
    expect(compact).toMatchObject({ model: 'gpt-4o', assistant_id: 'asst-1' });
  });

  it('derives response sender labels across endpoint families', () => {
    expect(getResponseSender({ endpoint: EModelEndpoint.openAI, model: 'gpt-4.5-preview' })).toBe(
      'GPT-4.5',
    );
    expect(getResponseSender({ endpoint: EModelEndpoint.openAI, model: 'o3' })).toBe('o3');
    expect(getResponseSender({ endpoint: EModelEndpoint.openAI, model: 'mistral-large' })).toBe(
      'Mistral',
    );
    expect(
      getResponseSender({
        endpoint: EModelEndpoint.openAI,
        model: 'anything',
        chatGptLabel: 'Custom Chat Label',
      }),
    ).toBe('Custom Chat Label');
    expect(getResponseSender({ endpoint: EModelEndpoint.anthropic, model: 'claude-3' })).toBe(
      'Claude',
    );
    expect(
      getResponseSender({
        endpoint: EModelEndpoint.google,
        model: 'gemini-2.5',
      }),
    ).toBe('Gemini');
    expect(getResponseSender({ endpoint: EModelEndpoint.google, model: 'code-bison' })).toBe(
      'Codey',
    );
    expect(getResponseSender({ endpoint: EModelEndpoint.google, model: 'text-bison' })).toBe(
      'PaLM2',
    );
    expect(
      getResponseSender({
        endpoint: EModelEndpoint.custom,
        model: 'custom-model',
        modelDisplayLabel: 'Local Model',
      }),
    ).toBe('Local Model');
    expect(getResponseSender({ endpoint: 'unknown' as EModelEndpoint, model: 'model' })).toBe('');
  });

  it('joins text content parts with spacing and finds the last separator', () => {
    expect(
      parseTextParts([
        { type: ContentTypes.TEXT, text: { value: 'Hello' } },
        { type: ContentTypes.TEXT, text: 'world' },
        { type: ContentTypes.IMAGE_FILE, image_file: { file_id: 'file-1' } },
        { type: ContentTypes.TEXT, text: '!' },
      ] as never),
    ).toBe('Hello world !');

    expect(findLastSeparatorIndex('hello. world? code```')).toBe('hello. world? code'.length);
    expect(findLastSeparatorIndex('no separators', ['|'])).toBe(-1);
  });
});

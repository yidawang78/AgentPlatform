const mockQueryData = new Map<string, any>();
const mockMutationConfigs: any[] = [];

const keyOf = (key: unknown) => JSON.stringify(key);

const mockQueryClient = {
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

jest.mock('recoil', () => ({
  useRecoilValue: jest.fn((atom: { key?: string }) => {
    if (atom.key === 'promptsName') {
      return 'search';
    }
    if (atom.key === 'promptsCategory') {
      return 'general';
    }
    if (atom.key === 'promptsPageSize') {
      return 10;
    }
    return undefined;
  }),
  atom: jest.fn((config) => config),
  atomFamily: jest.fn((config) => config),
  selector: jest.fn((config) => config),
  selectorFamily: jest.fn((config) => config),
}));

import * as promptMutations from './prompts';
import { dataService, QueryKeys } from '~/data-provider/data-provider/src';

global.structuredClone ??= (value: unknown) => JSON.parse(JSON.stringify(value));

const listKey = [QueryKeys.promptGroups, 'search', 'general', 10];
const allKey = [QueryKeys.allPromptGroups];

const seedQuery = (key: unknown, value: unknown) => {
  mockQueryData.set(keyOf(key), value);
};

const prompt = (id: string, groupId = 'group-1', text = `Prompt ${id}`) => ({
  _id: id,
  prompt: text,
  groupId,
});

const group = (id: string, extra: Record<string, unknown> = {}) => ({
  _id: id,
  id,
  name: `Group ${id}`,
  productionId: 'prompt-1',
  productionPrompt: prompt('prompt-1', id),
  projectIds: ['p1', 'p2', 'p3'],
  prompts: [prompt('prompt-1', id), prompt('prompt-2', id)],
  ...extra,
});

const groupList = (groups = [group('group-1')]) => ({
  pages: [{ promptGroups: groups, pageNumber: '1', pageSize: 10, pages: '1' }],
  pageParams: [null],
});

const mockService = (name: keyof typeof dataService, value: unknown) =>
  jest.spyOn(dataService, name as never).mockResolvedValue(value as never);

describe('prompt data-provider mutation hooks', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    jest.restoreAllMocks();
    mockMutationConfigs.length = 0;
    mockQueryData.clear();
  });

  it('optimistically updates prompt groups and rolls back on update errors', async () => {
    const originalGroup = group('group-1');
    const originalList = groupList([originalGroup]);
    seedQuery([QueryKeys.promptGroup, 'group-1'], originalGroup);
    seedQuery(listKey, originalList);
    seedQuery(allKey, [originalGroup]);

    mockService('updatePromptGroup', { name: 'Updated', projectIds: ['p1', 'p3'] });
    const onMutate = jest.fn();
    const onError = jest.fn();
    const onSuccess = jest.fn();
    const update = promptMutations.useUpdatePromptGroup({ onMutate, onError, onSuccess });

    await update.mutationFn({
      id: 'group-1',
      payload: { name: 'Updated', removeProjectIds: ['p2'] },
    });
    const context = update.onMutate({
      id: 'group-1',
      payload: { name: 'Updated', removeProjectIds: ['p2'] },
    });

    expect(mockQueryData.get(keyOf([QueryKeys.promptGroup, 'group-1']))).toMatchObject({
      name: 'Updated',
      projectIds: ['p1', 'p3'],
    });
    expect(onMutate).toHaveBeenCalled();

    update.onError(new Error('failed'), { id: 'group-1', payload: { name: 'Broken' } }, context);
    expect(mockQueryData.get(keyOf(listKey))).toEqual(originalList);
    expect(onError).toHaveBeenCalled();

    update.onSuccess({ name: 'Updated again' }, { id: 'group-1', payload: {} }, context);
    expect(mockQueryData.get(keyOf(allKey))[0]).toMatchObject({
      _id: 'group-1',
      name: 'Updated again',
    });
    expect(onSuccess).toHaveBeenCalled();
  });

  it('adds created prompts and prompt groups to query caches', async () => {
    seedQuery([QueryKeys.prompts, 'group-1'], [prompt('existing')]);
    seedQuery(listKey, groupList([group('group-1')]));
    seedQuery(allKey, [group('group-1')]);

    const response = {
      prompt: prompt('prompt-new'),
      group: group('group-2', { name: 'New group' }),
    };
    mockService('createPrompt', response);
    const onSuccess = jest.fn();
    const create = promptMutations.useCreatePrompt({ onSuccess });

    await create.mutationFn({ prompt: { groupId: 'group-1', prompt: 'new' } });
    create.onSuccess(response, { prompt: { groupId: 'group-1', prompt: 'new' } }, 'ctx');

    expect(mockQueryData.get(keyOf([QueryKeys.prompts, 'group-1']))[0]).toMatchObject({
      _id: 'prompt-new',
    });
    expect(mockQueryData.get(keyOf(listKey)).pages[0].promptGroups[0]).toMatchObject({
      _id: 'group-2',
    });
    expect(mockQueryData.get(keyOf(allKey)).map((item) => item._id)).toContain('group-2');
    expect(onSuccess).toHaveBeenCalledWith(response, { prompt: { groupId: 'group-1', prompt: 'new' } }, 'ctx');
  });

  it('deletes prompts or entire prompt groups from caches', async () => {
    seedQuery([QueryKeys.prompts, 'group-1'], [prompt('prompt-1'), prompt('prompt-2')]);
    seedQuery([QueryKeys.promptGroup, 'group-1'], group('group-1'));
    seedQuery(listKey, groupList([group('group-1'), group('group-2')]));
    seedQuery(allKey, [group('group-1'), group('group-2')]);

    mockService('deletePrompt', {});
    const deletePrompt = promptMutations.useDeletePrompt();
    await deletePrompt.mutationFn({ _id: 'prompt-1', groupId: 'group-1' });
    deletePrompt.onSuccess({}, { _id: 'prompt-1', groupId: 'group-1' });

    expect(mockQueryData.get(keyOf([QueryKeys.prompts, 'group-1']))).toEqual([
      prompt('prompt-2'),
    ]);

    const deleteGroupResponse = { promptGroup: { id: 'group-2' } };
    mockService('deletePrompt', deleteGroupResponse);
    await deletePrompt.mutationFn({ _id: 'prompt-x', groupId: 'group-2' });
    deletePrompt.onSuccess(deleteGroupResponse, { _id: 'prompt-x', groupId: 'group-2' });
    expect(mockQueryData.get(keyOf(listKey)).pages[0].promptGroups.map((item) => item._id)).toEqual([
      'group-1',
    ]);
    expect(mockQueryData.get(keyOf(allKey)).map((item) => item._id)).toEqual(['group-1']);

    mockService('deletePromptGroup', { ok: true });
    const deletePromptGroup = promptMutations.useDeletePromptGroup();
    await deletePromptGroup.mutationFn({ id: 'group-1' });
    deletePromptGroup.onSuccess({ ok: true }, { id: 'group-1' });
    expect(mockQueryData.get(keyOf(listKey)).pages[0].promptGroups).toEqual([]);
    expect(mockQueryData.get(keyOf(allKey))).toEqual([]);
  });

  it('updates prompt labels and production prompt state', async () => {
    seedQuery([QueryKeys.promptGroup, 'group-1'], group('group-1'));
    seedQuery(listKey, groupList([group('group-1')]));
    seedQuery(allKey, [group('group-1')]);

    mockService('updatePromptLabels', { labels: ['team'] });
    const labelSuccess = jest.fn();
    const labels = promptMutations.useUpdatePromptLabels({ onSuccess: labelSuccess });
    await labels.mutationFn({ id: 'prompt-1', payload: { labels: ['team'] } });
    labels.onSuccess({ labels: ['team'] }, { id: 'prompt-1', payload: { labels: ['team'] } }, 'ctx');
    expect(labelSuccess).toHaveBeenCalledWith(
      { labels: ['team'] },
      { id: 'prompt-1', payload: { labels: ['team'] } },
      'ctx',
    );

    mockService('makePromptProduction', { ok: true });
    const productionSuccess = jest.fn();
    const production = promptMutations.useMakePromptProduction({ onSuccess: productionSuccess });
    const variables = {
      groupId: 'group-1',
      id: 'prompt-2',
      productionPrompt: prompt('prompt-2'),
    };
    const context = production.onMutate(variables);
    await production.mutationFn(variables);

    expect(mockQueryData.get(keyOf([QueryKeys.promptGroup, 'group-1']))).toMatchObject({
      productionId: 'prompt-2',
      productionPrompt: prompt('prompt-2'),
    });

    production.onSuccess({ ok: true }, variables, context);
    expect(mockQueryData.get(keyOf(allKey))[0]).toMatchObject({
      productionId: 'prompt-2',
    });
    expect(productionSuccess).toHaveBeenCalledWith({ ok: true }, variables, context);

    production.onError(new Error('failed'), variables, context);
    expect(mockQueryData.get(keyOf(listKey))).toEqual(context.previousListData);
  });
});

import {
  addFileToCache,
  fileTypes,
  formatBytes,
  formatDate,
  getFileType,
  validateFiles,
} from './files';
import { QueryKeys, supportedMimeTypes } from '~/data-provider/data-provider/src';

const makeFile = (name: string, type: string, size = 4) => {
  const file = new File(['x'.repeat(size)], name, { type });
  Object.defineProperty(file, 'size', { value: size });
  return file;
};

describe('file utilities', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    jest.spyOn(console, 'warn').mockImplementation();
    jest.spyOn(console, 'log').mockImplementation();
  });

  afterEach(() => {
    jest.restoreAllMocks();
  });

  it('maps file types by exact, excel, partial, category, and default matches', () => {
    expect(getFileType('application/pdf')).toBe(fileTypes['application/pdf']);
    expect(getFileType('application/vnd.ms-excel').title).toBe('Spreadsheet');
    expect(getFileType('text/x-python').title).toBe('Code');
    expect(getFileType('text/plain').title).toBe('Document');
    expect(getFileType('application/octet-stream')).toBe(fileTypes.file);
  });

  it('formats file dates and byte values', () => {
    expect(formatDate('')).toBe('');
    expect(formatDate('2026-06-12T08:00:00.000Z')).toMatch(/12 Jun 2026/);
    expect(formatDate('2026-06-12T08:00:00.000Z', true)).toMatch(/\d+\/\d+\/\d+/);
    expect(formatBytes(0)).toBe(0);
    expect(formatBytes(1024)).toBe(1);
    expect(formatBytes(1536, 1)).toBe(1.5);
    expect(formatBytes(1536, -1)).toBe(2);
  });

  it('adds new files to query cache and skips missing or duplicate caches', () => {
    const queryClient = {
      getQueryData: jest.fn(),
      setQueryData: jest.fn(),
    };

    queryClient.getQueryData.mockReturnValue(undefined);
    addFileToCache(queryClient as never, { file_id: 'file-1', filename: 'a.txt' } as never);
    expect(queryClient.setQueryData).not.toHaveBeenCalled();

    queryClient.getQueryData.mockReturnValue([{ file_id: 'file-1', filename: 'a.txt' }]);
    addFileToCache(queryClient as never, { file_id: 'file-1', filename: 'a.txt' } as never);
    expect(queryClient.setQueryData).not.toHaveBeenCalled();

    queryClient.getQueryData.mockReturnValue([{ file_id: 'file-1', filename: 'a.txt' }]);
    addFileToCache(queryClient as never, { file_id: 'file-2', filename: 'b.txt' } as never);
    expect(queryClient.setQueryData).toHaveBeenCalledWith(
      [QueryKeys.files],
      [
        { file_id: 'file-2', filename: 'b.txt' },
        { file_id: 'file-1', filename: 'a.txt' },
      ],
    );
  });

  it('validates file lists and reports common upload errors', () => {
    const setError = jest.fn();
    const showToast = jest.fn();
    const localize = jest.fn((key, params) => `${key}:${params?.name ?? ''}:${params?.size ?? ''}`);
    const baseOptions = {
      files: new Map(),
      setError,
      showToast,
      localize,
      size: 1,
      endpointFileConfig: {
        fileLimit: 10,
        fileSizeLimit: 1024,
        totalSizeLimit: 2048,
        supportedMimeTypes,
      },
    };

    expect(validateFiles({ ...baseOptions, fileList: [] })).toBe(false);
    expect(setError).toHaveBeenLastCalledWith('com_error_files_empty');

    expect(
      validateFiles({
        ...baseOptions,
        fileList: [makeFile('huge.txt', 'text/plain', 2 * 1024 * 1024)],
      }),
    ).toBe(false);
    expect(showToast).toHaveBeenCalledWith({
      message: 'com_file_size_exceed_limit:huge.txt:1',
      status: 'error',
    });

    expect(validateFiles({ ...baseOptions, fileList: [makeFile('unknown.bin', '', 4)] })).toBe(
      false,
    );
    expect(setError).toHaveBeenLastCalledWith('Unable to determine file type for: unknown.bin');

    expect(
      validateFiles({
        ...baseOptions,
        fileList: [makeFile('image.bmp', 'image/bmp', 4)],
      }),
    ).toBe(false);
    expect(setError).toHaveBeenLastCalledWith('Currently, unsupported file type: image/bmp');

    expect(
      validateFiles({
        ...baseOptions,
        fileList: [makeFile('large.txt', 'text/plain', 1024)],
      }),
    ).toBe(false);
    expect(setError).toHaveBeenLastCalledWith('File size exceeds 0.0009765625 MB.');

    expect(
      validateFiles({
        ...baseOptions,
        files: new Map([
          [
            'existing',
            {
              file: makeFile('duplicate.txt', 'text/plain', 4),
              filename: 'duplicate.txt',
              size: 4,
              type: 'text/plain',
            },
          ],
        ]),
        fileList: [makeFile('duplicate.txt', 'text/plain', 4)],
      }),
    ).toBe(false);
    expect(setError).toHaveBeenLastCalledWith('com_error_files_dupe');

    const inferredTypeFile = makeFile('script.py', '', 4);
    expect(
      validateFiles({
        ...baseOptions,
        fileList: [inferredTypeFile],
      }),
    ).toBe(true);
  });

  it('rejects total-size overflow after individual files pass validation', () => {
    const setError = jest.fn();
    const result = validateFiles({
      files: new Map([
        [
          'existing',
          {
            file: makeFile('existing.txt', 'text/plain', 1000),
            filename: 'existing.txt',
            size: 1000,
            type: 'text/plain',
          },
        ],
      ]),
      fileList: [makeFile('incoming.txt', 'text/plain', 1000)],
      setError,
      showToast: jest.fn(),
      localize: jest.fn(),
      size: 1,
      endpointFileConfig: {
        fileLimit: 10,
        fileSizeLimit: 2000,
        totalSizeLimit: 1500,
        supportedMimeTypes,
      },
    });

    expect(result).toBe(false);
    expect(setError).toHaveBeenCalledWith('The total size of the files cannot exceed 0.001430511474609375 MB.');
  });
});

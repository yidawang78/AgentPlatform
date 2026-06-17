import axios from 'axios';
import React from 'react';
import {
  capitalizeFirstLetter,
  copyText,
  downloadFile,
  extractContent,
  formatDate,
  formatStrTime,
  formatTime,
  generateUUID,
  getFileExtension,
  handleDoubleClick,
  normalizeLayout,
  playDing,
  toggleNav,
} from './index';

jest.mock('axios', () => {
  const instance = {
    interceptors: {
      request: { use: jest.fn() },
      response: { use: jest.fn() },
    },
    get: jest.fn(),
    post: jest.fn(),
    put: jest.fn(),
    delete: jest.fn(),
  };
  return {
    __esModule: true,
    default: {
      get: jest.fn(),
      create: jest.fn(() => instance),
    },
  };
});

describe('utils index exports', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    jest.useRealTimers();
    document.body.innerHTML = '';
  });

  it('formats strings, layouts and dates', () => {
    expect(capitalizeFirstLetter('hello')).toBe('Hello');
    expect(extractContent('plain')).toBe('plain');
    expect(
      extractContent(
        React.createElement('span', null, [
          React.createElement(React.Fragment, { key: 'a' }, 'a'),
          React.createElement('b', { key: 'b' }, 'b'),
        ]),
      ),
    ).toBe('ab');
    expect(normalizeLayout([50, 50])).toEqual([50, 50]);
    expect(normalizeLayout([1, 1, 1])).toEqual([33.33, 33.33, 33.34]);
    expect(formatTime('2026-06-12T10:11:12')).toBe('2026/06/12 10:11:12');
    expect(formatTime('2026-06-12T10:11:12', true)).toBe('2026/06/12 10:11');
    expect(formatDate(new Date('2026-06-12T03:04:05'), 'yyyy-MM-dd HH:mm:ss')).toBe(
      '2026-06-12 03:04:05',
    );
  });

  it('formats relative string times against the current day', () => {
    jest.useFakeTimers().setSystemTime(new Date('2026-06-12T08:00:00'));
    expect(formatStrTime('2026-06-12T09:10:00', 'yyyy-MM-dd')).toBe('09:10');
    expect(formatStrTime('2026-06-11T09:10:00', 'yyyy-MM-dd')).toBe('2026-06-11');
    expect(formatStrTime('', 'yyyy-MM-dd')).toBe('');
  });

  it('copies text through clipboard or DOM fallback', async () => {
    const writeText = jest.fn().mockResolvedValue(undefined);
    Object.defineProperty(navigator, 'clipboard', {
      configurable: true,
      value: { writeText },
    });
    await copyText('hello');
    expect(writeText).toHaveBeenCalledWith('hello');

    Object.defineProperty(navigator, 'clipboard', {
      configurable: true,
      value: undefined,
    });
    Object.defineProperty(document, 'execCommand', {
      configurable: true,
      value: jest.fn(),
    });
    const execCommand = jest.spyOn(document, 'execCommand').mockReturnValue(true);
    const copied = await copyText('fallback');
    expect(copied).toBeUndefined();
    expect(execCommand).toHaveBeenCalledWith('copy');

    const node = document.createElement('div');
    node.innerText = 'dom text';
    document.body.appendChild(node);
    await expect(copyText(node)).resolves.toBe('dom text');
  });

  it('downloads files through axios and object URLs', async () => {
    const createObjectURL = jest.fn().mockReturnValue('blob:download');
    const revokeObjectURL = jest.fn();
    Object.defineProperty(URL, 'createObjectURL', { configurable: true, value: createObjectURL });
    Object.defineProperty(URL, 'revokeObjectURL', { configurable: true, value: revokeObjectURL });
    const click = jest.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(jest.fn());
    jest.spyOn(console, 'log').mockImplementation(jest.fn());
    (axios.get as jest.Mock).mockResolvedValue({ data: 'content' });

    await downloadFile('/file.txt', 'file.txt');

    expect(axios.get).toHaveBeenCalledWith('/file.txt', { responseType: 'blob' });
    expect(createObjectURL).toHaveBeenCalled();
    expect(click).toHaveBeenCalled();
    expect(revokeObjectURL).toHaveBeenCalledWith('blob:download');
  });

  it('handles audio lifecycle for ding playback', async () => {
    const listeners: Record<string, () => void> = {};
    const remove = jest.fn();
    const play = jest.fn().mockResolvedValue(undefined);
    const AudioMock = jest.fn().mockImplementation(() => ({
      volume: 0,
      play,
      remove,
      addEventListener: (event: string, callback: () => void) => {
        listeners[event] = callback;
      },
    }));
    Object.defineProperty(window, 'Audio', { configurable: true, value: AudioMock });

    playDing();
    expect(AudioMock).toHaveBeenCalledWith('/workspace/assets/ding.wav');
    listeners.ended();
    listeners.error();
    expect(remove).toHaveBeenCalledTimes(2);

    play.mockRejectedValueOnce(new Error('blocked'));
    jest.spyOn(console, 'error').mockImplementation(jest.fn());
    playDing();
    await Promise.resolve();
    expect(remove).toHaveBeenCalledTimes(3);
  });

  it('selects node contents on double click and leaves toggleNav as a no-op', () => {
    const target = document.createElement('div');
    target.textContent = 'select me';
    document.body.appendChild(target);
    const removeAllRanges = jest.fn();
    const addRange = jest.fn();
    jest.spyOn(window, 'getSelection').mockReturnValue({ removeAllRanges, addRange } as any);

    handleDoubleClick({ target } as any);

    expect(removeAllRanges).toHaveBeenCalled();
    expect(addRange).toHaveBeenCalled();

    const button = document.createElement('button');
    button.id = 'toggle-left-nav';
    button.setAttribute('aria-expanded', 'false');
    const click = jest.spyOn(button, 'click');
    document.body.appendChild(button);
    toggleNav(true);
    expect(click).not.toHaveBeenCalled();
  });

  it('generates ids and extracts filename extensions', () => {
    const random = jest.spyOn(Math, 'random').mockReturnValue(0.5);
    expect(generateUUID(8)).toMatch(/^[0-9a-f]{8}$/);
    expect(random).toHaveBeenCalled();
    expect(getFileExtension('C:/tmp/report.final.pdf')).toBe('PDF');
    expect(getFileExtension('no-extension')).toBe('');
    expect(getFileExtension('')).toBe('');
  });
});

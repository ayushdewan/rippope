import type { CloudBridge } from "../bridge/cloudBridge";

export interface MountHostOptions {
  canvas: HTMLCanvasElement;
  keys: HTMLTextAreaElement;
  word: HTMLDivElement | null;
  bridge: CloudBridge;
  isOverlayOpen: () => boolean;
}

export interface MountedRippopeHost {
  ready: Promise<void>;
  unmount: () => void;
}

export declare function mountRippopeHost(options: MountHostOptions): MountedRippopeHost;

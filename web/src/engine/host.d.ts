import type { CloudBridge } from "../bridge/cloudBridge";

export interface MountHostOptions {
  canvas: HTMLCanvasElement;
  keys: HTMLTextAreaElement;
  word: HTMLDivElement | null;
  bridge: CloudBridge;
  isOverlayOpen: () => boolean;
  /** Hears how much of the night the amphitheatre has to show, from 0 to 1. That stays 0 without a night picture. */
  onNight: (night: number) => void;
}

export interface MountedRippopeHost {
  ready: Promise<void>;
  unmount: () => void;
}

export declare function mountRippopeHost(options: MountHostOptions): MountedRippopeHost;

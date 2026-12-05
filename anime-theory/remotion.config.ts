import { Config } from '@remotion/cli/config';

Config.setOverwriteOutput(true);
Config.setConcurrency(4);
Config.setVideoImageFormat('jpeg');
Config.setJpegQuality(92);
Config.setEntryPoint('src/index.tsx');

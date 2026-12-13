// The retro look: render small (360x640), then scale 3x with no smoothing; snap vertices to a
// coarse grid so the shapes wobble; ordered (Bayer) dither down to 5 bits per channel.
import * as THREE from 'three';

export const RW = 360, RH = 640;          // internal render size
export const SCALE = 3;                   // shown at 1080x1920

export function makeMaterials() {
  const SNX = (RW / 2).toFixed(1), SNY = (RH / 2).toFixed(1);

  function ps1(m) {
    m.onBeforeCompile = (sh) => {
      sh.vertexShader = sh.vertexShader.replace('#include <project_vertex>', `#include <project_vertex>
        if (gl_Position.w > 0.0) { vec2 sn = vec2(${SNX}, ${SNY});
          gl_Position.xy = floor(gl_Position.xy / gl_Position.w * sn + 0.5) / sn * gl_Position.w; }`);
      sh.fragmentShader = sh.fragmentShader.replace('#include <dithering_fragment>', `#include <dithering_fragment>
        { const float BY[16] = float[16](0.,8.,2.,10.,12.,4.,14.,6.,3.,11.,1.,9.,15.,7.,13.,5.);
          ivec2 q = ivec2(mod(gl_FragCoord.xy, 4.0));
          float th = (BY[q.x + q.y * 4] + 0.5) / 16.0 - 0.5;
          gl_FragColor.rgb = clamp(floor(gl_FragColor.rgb * 31.0 + th + 0.5) / 31.0, 0.0, 1.0); }`);
    };
    m.customProgramCacheKey = () => 'ps1';
    return m;
  }

  const lam = (o) => ps1(new THREE.MeshLambertMaterial(Object.assign({ flatShading: true }, o)));
  const basic = (o) => ps1(new THREE.MeshBasicMaterial(o));

  return { ps1, lam, basic };
}

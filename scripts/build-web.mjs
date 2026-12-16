// web/ (oyunun kaynağı) → www/ (Capacitor paketi). CDN'ler ve Google Fonts yerel dosyalarla değiştirilir.
import { readFileSync, writeFileSync, mkdirSync, cpSync, rmSync, readdirSync } from 'node:fs';
import { execFileSync } from 'node:child_process';

rmSync('www', { recursive: true, force: true });
cpSync('web', 'www', { recursive: true, filter: (s) => !/_test\.html$|\.DS_Store$|^web\/item(\/|$)/.test(s) });

// three.js r128 + GLTFLoader
mkdirSync('www/vendor', { recursive: true });
cpSync('node_modules/three/build/three.min.js', 'www/vendor/three.min.js');
cpSync('node_modules/three/examples/js/loaders/GLTFLoader.js', 'www/vendor/GLTFLoader.js');

// Fontlar (latin + latin-ext: Türkçe karakterler)
mkdirSync('www/fonts', { recursive: true });
const fonts = [['barlow', 'Barlow', [400, 600, 700]], ['barlow-condensed', 'Barlow Condensed', [600, 800]], ['grand-hotel', 'Grand Hotel', [400]]];
let css = '';
for (const [pkg, fam, ws] of fonts) {
  const dir = `node_modules/@fontsource/${pkg}/files`;
  const files = readdirSync(dir);
  for (const w of ws) for (const sub of ['latin-ext', 'latin']) {
    const f = `${pkg}-${sub}-${w}-normal.woff2`;
    if (!files.includes(f)) continue;
    cpSync(`${dir}/${f}`, `www/fonts/${f}`);
    const range = sub === 'latin'
      ? 'U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD'
      : 'U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+0304,U+0308,U+0329,U+1D00-1DBF,U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C0,U+2113,U+2C60-2C7F,U+A720-A7FF';
    css += `@font-face{font-family:'${fam}';font-style:normal;font-weight:${w};font-display:swap;src:url(${f}) format('woff2');unicode-range:${range}}\n`;
  }
}
writeFileSync('www/fonts/fonts.css', css);

let html = readFileSync('web/index.html', 'utf8');
const rep = (a, b) => { if (!html.includes(a)) throw new Error('build: bulunamadı → ' + a.slice(0, 80)); html = html.replace(a, b); };
rep('<script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>', '<script src="vendor/three.min.js"></script>');
rep('<script src="https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/loaders/GLTFLoader.js"></script>', '<script src="vendor/GLTFLoader.js"></script>');
html = html.replace(/<link rel="preconnect"[^>]*>\n?/g, '');
html = html.replace(/<link href="https:\/\/fonts\.googleapis\.com[^>]*>/, '<link rel="stylesheet" href="fonts/fonts.css">');
html = html.replace(/<meta name="claude:[^>]*>\n?/g, '');
rep('<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">',
  '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover,user-scalable=no">\n<meta name="theme-color" content="#0b1622">\n<script src="native.js"></script>\n<style>html,body{-webkit-user-select:none;user-select:none;-webkit-touch-callout:none;-webkit-tap-highlight-color:transparent;overscroll-behavior:none}.note{display:none}input,textarea{-webkit-user-select:text;user-select:text}</style>');
if (/https?:\/\/(cdn|fonts)\./.test(html)) throw new Error('build: hâlâ dış bağlantı var');
writeFileSync('www/index.html', html);

execFileSync('npx', ['esbuild', 'native/native.js', '--bundle', '--minify', '--format=iife', '--target=safari15', '--outfile=www/native.js'], { stdio: 'inherit' });
console.log('www/ hazır:', (html.length / 1024).toFixed(0) + ' KB index.html');

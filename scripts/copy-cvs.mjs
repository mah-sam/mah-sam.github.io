// Runs after `astro build`: copies each CV PDF listed in src/cv-links.mjs from CV/
// into the build, next to the page that opens it. Takes the build folder as an
// optional argument (default dist).
//
// It also adds a Disallow line to the built robots.txt for /cv/ (transcript,
// certificates and older CV files) and for each CV link, so search engines do not
// crawl the PDFs. A noindex tag cannot reach a PDF, and GitHub Pages cannot send
// the X-Robots-Tag header, so robots.txt is the only lever.
import { copyFileSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { cvs } from '../src/cv-links.mjs';

const outDir = process.argv[2] ?? 'dist';

for (const { slug, source, file } of cvs) {
  mkdirSync(`${outDir}/${slug}`, { recursive: true });
  copyFileSync(`CV/${source}`, `${outDir}/${slug}/${file}`);
}

const robotsPath = `${outDir}/robots.txt`;
const robots = readFileSync(robotsPath, 'utf8');
const anchor = /^Allow: \/(\r?\n)/m;
const match = robots.match(anchor);
if (!match) {
  throw new Error(`${robotsPath} has no "Allow: /" line to put the CV Disallow lines after`);
}
const eol = match[1];
const paths = [...new Set(['cv', ...cvs.map(({ slug }) => slug)])];
const disallow = paths.map((p) => `Disallow: /${p}/${eol}`).join('');
writeFileSync(robotsPath, robots.replace(anchor, `${match[0]}${disallow}`));

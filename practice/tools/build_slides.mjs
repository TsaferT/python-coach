import fs from 'node:fs/promises';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { createRequire } from 'node:module';
import { fileURLToPath, pathToFileURL } from 'node:url';

process.on('uncaughtException', error => {
  console.error(error.stack ?? error.message);
  process.exitCode = 1;
});

const root = fileURLToPath(new URL('../', import.meta.url));
const output = path.join(root, 'report');
const work = path.join(root, '.work', 'slides');
const require = createRequire(path.join(process.env.LAB_NODE_MODULES, 'practice.cjs'));
const { Presentation, PresentationFile } = await import(pathToFileURL(require.resolve('@oai/artifact-tool')).href);
const skill = process.env.LAB_PRESENTATIONS_SKILL;
const helpersPath = path.join(skill, 'container_tools', 'artifact_tool_utils.mjs');
const { finalizePresentation, makeSpeakerNotesParagraphs, applyPresentationChartFont } =
  await import(pathToFileURL(helpersPath).href);
const { defineLayoutSlot, fillLayoutSlot } = await import(pathToFileURL(
  path.join(skill, 'container_tools', 'native_layout_slots.mjs')).href);

const report = await fs.readFile(path.join(output, 'report.md'), 'utf8');
const rows = report.split(/\r?\n/).filter(line => line.startsWith('| Raspberry Pi ')).map(line => {
  const [name, info, figures, link, date] = line.split('|').slice(1, -1).map(s => s.trim());
  const [, cpu, ghz, ram, price] = figures.match(/4 ядра (Cortex-\w+), ([\d,]+) ГГц\. ОЗУ при анонсе — (.+?)\. Стартовая цена — (\d+) USD\./);
  const [, source] = link.match(/\((https:[^)]+)\)/);
  return { name, short: name.replace('Raspberry Pi ', 'Pi ').replace('Pi Zero', 'Zero'),
    info, cpu, ghz, ram, price: Number(price), source, date: date.split('-').reverse().join('.') };
});
if (rows.length !== 3) throw new Error('Exactly three sourced products are required in report.md.');

const slides = Presentation.create({slideSize: {width: 1280, height: 720}});
const FONT = 'Arial';
const INK = '#15333A';
const MUTED = '#486066';
const GREEN = '#246554';
const LIGHT = '#F5F7F0';
const SURFACE = '#E5EEE7';
const DARK = '#193F39';
const WHITE = '#FFFFFF';
const LINE = '#C5D5C9';
const NONE = {style: 'solid', fill: 'none', width: 0};
const style = (pt, options = {}) => ({typeface: FONT, fontSize: `${pt}pt`, color: INK,
  insets: 0, verticalAlignment: 'middle', wrap: 'none', ...options});
const chartText = pt => ({typeface: FONT, fontSize: `${pt}pt`, color: INK});

const master = slides.masters.add('Raspberry Pi Research');
const layout = slides.layouts.add('Research body');
layout.setParentLayoutId(master.id);
const heading = defineLayoutSlot(layout, {
  name: 'Title', type: 'title', index: 0,
  position: {left: 80, top: 62, width: 1120, height: 69},
  style: style(36, {bold: true}),
});

function box(slide, name, value, left, top, width, height, pt, options = {}) {
  const shape = slide.shapes.add({name, geometry: 'textbox', position: {left, top, width, height}, fill: 'none', line: NONE});
  shape.text = value;
  shape.text.style = style(pt, options);
  return shape;
}

function block(slide, name, left, top, width, height, fill) {
  slide.shapes.add({name, geometry: 'rect', position: {left, top, width, height}, fill, line: NONE});
}

function page(title) {
  const slide = slides.slides.add({layoutId: layout.id});
  slide.background.fill = LIGHT;
  fillLayoutSlot(slide, heading, title);
  return slide;
}

function notes(slide, cues, sources = rows.map(row => row.source)) {
  slide.speakerNotes.text = makeSpeakerNotesParagraphs({cues, sources});
}

function rowsOfText(slide, lines, start = 222) {
  lines.forEach(([label, explanation], index) => {
    const top = start + index * 110;
    block(slide, `Divider ${index + 1}`, 80, top, 1120, 1, LINE);
    box(slide, `Line ${index + 1} label`, label, 80, top + 20, 337, 56, 20, {bold: true});
    box(slide, `Line ${index + 1} detail`, explanation, 427, top + 20, 773, 56, 18);
  });
}

const cover = slides.slides.add();
cover.background.fill = DARK;
block(cover, 'Model names background', 720, 0, 560, 720, SURFACE);
box(cover, 'Context', 'Практическая работа в OpenCode', 76, 120, 575, 42, 17, {color: '#BFDFCE'});
box(cover, 'Title', 'Три модели\nRaspberry Pi', 76, 210, 585, 184, 48,
  {bold: true, color: WHITE, wrap: 'square'});
box(cover, 'Subtitle', 'Сравнение по анонсам 2019–2023 годов', 76, 472, 575, 34, 17, {color: '#D5E9DF'});
box(cover, 'Models', 'Zero 2 W, Pi 4 Model B, Pi 5', 760, 327, 480, 66, 23,
  {bold: true, color: GREEN, alignment: 'center'});
notes(cover, ['Поясните, что сравниваются характеристики на дату анонса.']);

const method = page('Цель и метод');
rowsOfText(method, [
  ['Цель', 'Выяснить, чем отличаются три платы Raspberry Pi.'],
  ['Источники', 'Взяли характеристики из официальных анонсов.'],
  ['Метод', 'Сопоставили процессор, ОЗУ, интерфейсы и стартовую цену.'],
]);
notes(method, ['Для каждой платы использованы конфигурации, указанные в её анонсе.']);

for (const item of rows) {
  const slide = page(item.name);
  box(slide, 'Subtitle', item.info.replace(/\.$/, ''), 80, 148, 1120, 38, 17, {color: MUTED});
  block(slide, 'CPU panel', 729, 242, 471, 338, SURFACE);
  box(slide, 'Processor', `${item.cpu}, ${item.ghz} ГГц`, 752, 369, 425, 76, 25,
    {bold: true, color: GREEN, alignment: 'center'});
  box(slide, 'RAM', `ОЗУ при анонсе — ${item.ram}`, 80, 272, 630, 57, 21, {bold: true});
  box(slide, 'Launch price', `Стартовая цена — $${item.price}`, 80, 363, 630, 57, 21, {bold: true});
  box(slide, 'Announcement date', `Дата анонса — ${item.date}`, 80, 454, 630, 57, 19, {color: MUTED});
  notes(slide, [item.info], [item.source]);
}

const compare = page('Сравнение характеристик');
const cells = [['Модель', 'Процессор', 'ОЗУ', 'Цена, USD'], ...rows.map(item =>
  [item.short, `${item.cpu}, ${item.ghz} ГГц`, item.ram, String(item.price)])];
const table = compare.tables.add({rows: 4, columns: 4, left: 80, top: 215,
  width: 1120, height: 320, columnWidths: [276, 340, 266, 238], values: cells});
table.styleOptions = {headerRow: false, bandedRows: false};
table.borders.assign({style: 'solid', fill: LINE, width: 1});
for (let row = 0; row < cells.length; row++) {
  table.rows[row].height = 80;
  for (let column = 0; column < cells[row].length; column++) {
    const cell = table.getCell(row, column);
    cell.fill = row === 0 ? DARK : row % 2 === 0 ? SURFACE : WHITE;
    cell.text.style = style(18, {color: row === 0 ? WHITE : INK, bold: row === 0 || column === 0,
      alignment: column === 3 ? 'right' : 'left', insets: {left: 14, right: 14}});
  }
}
box(compare, 'Scope note', 'Конфигурации и стартовые цены из анонсов производителя.', 80, 566, 1115, 33, 14, {color: MUTED});
notes(compare, ['Базовые комплектации разных моделей содержали разный объём оперативной памяти.']);

const prices = page('Стартовые цены');
box(prices, 'Subtitle', 'Базовые комплектации на дату анонса, USD', 80, 150, 1120, 40, 19, {color: MUTED});
const chart = prices.charts.add('bar', {
  position: {left: 111, top: 218, width: 1031, height: 391},
  categories: rows.map(item => item.short),
  series: [{name: 'Цена, USD', values: rows.map(item => item.price), fill: GREEN}],
  hasLegend: false,
  dataLabels: {showValue: true, position: 'outEnd', textStyle: chartText(18)},
  xAxis: {textStyle: chartText(16)},
  yAxis: {min: 0, max: 70, majorUnit: 10, textStyle: chartText(12),
    majorGridlines: {style: 'solid', fill: LINE, width: 1}},
});
applyPresentationChartFont(chart, {fontFamily: FONT});
notes(prices, ['Сравниваются объявленные цены на старте, без пересчёта по инфляции.']);

const ports = page('Связь и периферия');
rowsOfText(ports, [
  [rows[0].short, 'Wi-Fi 2,4 ГГц, Bluetooth 4.2, mini HDMI'],
  [rows[1].short, 'Gigabit Ethernet, USB 3.0, два дисплея до 4K'],
  [rows[2].short, 'PCIe 2.0 ×1, Gigabit Ethernet, два дисплея 4K при 60 Гц'],
]);
notes(ports, ['Проверьте, какому проекту нужна проводная сеть или дополнительная периферия.']);

const conclusion = page('Выводы по сценариям');
rowsOfText(conclusion, [
  ['Компактный прототип', 'Zero 2 W при небольших требованиях к памяти.'],
  ['Учебное рабочее место', 'Pi 4 Model B для мониторов и внешних USB-устройств.'],
  ['Расширение по PCIe', 'Pi 5 для периферии, которой требуется PCIe.'],
]);
notes(conclusion, ['Эти сценарии основаны на интерфейсах и конфигурациях. Для оценки скорости конкретной программы нужен отдельный тест.']);

const sources = page('Источники');
box(sources, 'Subtitle', 'Официальные анонсы Raspberry Pi', 80, 150, 1120, 40, 19, {color: MUTED});
rows.forEach((item, index) => {
  const top = 255 + index * 101;
  block(sources, `Source divider ${index + 1}`, 80, top - 15, 1120, 1, LINE);
  const link = box(sources, `Source ${index + 1}`, item.name, 80, top, 800, 54, 22, {bold: true, color: GREEN});
  const range = link.text.get(item.name);
  range.link = {uri: item.source, isExternal: true};
  range.color = GREEN;
  box(sources, `Date ${index + 1}`, item.date, 933, top, 267, 54, 18, {color: MUTED, alignment: 'right'});
});
notes(sources, ['Ссылки на слайде открывают первичные публикации.']);

await fs.mkdir(work, {recursive: true});
const draft = path.join(work, 'candidate.pptx');
const final = path.join(output, 'presentation.pptx');
await (await PresentationFile.exportPptx(slides)).save(draft);
execFileSync(process.env.LAB_PYTHON, [path.join(root, 'tools', 'style_chart_data.py'), draft], {stdio: 'inherit'});
await finalizePresentation({
  workspaceDir: root, candidatePath: draft, finalPath: final, explicitTotalSlideCount: 10,
  requiredNativeTableOwnerSlides: [6], requiredNativeChartOwnerSlides: [7],
  pythonExecutable: process.env.LAB_PYTHON,
  integrityValidatorPath: path.join(skill, 'container_tools', 'inspect_presentation_package_integrity.py'),
  layoutValidatorPath: path.join(skill, 'container_tools', 'inspect_presentation_layout_geometry.py'),
  layoutArgs: ['--expected-slide-size-emu', '12192000,6858000', '--require-native-table-slide', '6'],
  fontPolicy: {basis: 'design', families: [FONT]},
  verifyArtifactToolImport: true, receiptPath: path.join(work, 'validation.json'),
});

for (const [index, slide] of slides.slides.items.entries()) {
  const png = await slides.export({slide, format: 'png', scale: 1});
  await fs.writeFile(path.join(work, `slide-${String(index + 1).padStart(2, '0')}.png`), new Uint8Array(await png.arrayBuffer()));
}
console.log('Slides: 10, with native comparison table, price chart and source links.');

/* 글자 인식 워커. build.py 가 tesseract-core 스크립트 바로 뒤에 붙여 Blob 워커로 실행합니다.
   네트워크를 쓰지 않습니다: 엔진(wasm)과 언어 데이터는 모두 페이지 안에서 건네받습니다. */
'use strict';
let M = null, api = null;
self.onmessage = async function (e) {
  const d = e.data;
  try {
    if (d.cmd === 'init') {
      M = await TesseractCore({ print: function () {}, printErr: function () {} });
      const names = Object.keys(d.langs);
      names.forEach(function (k) { M.FS.writeFile('/' + k + '.traineddata', new Uint8Array(d.langs[k])); });
      api = new M.TessBaseAPI();
      const st = api.Init('/', names.join('+'), 1); // 1 = LSTM 엔진
      if (st !== 0) throw new Error('엔진 초기화 실패 (' + st + ')');
      self.postMessage({ id: d.id, ok: true });
    } else if (d.cmd === 'ocr') {
      M.FS.writeFile('/input', new Uint8Array(d.png));
      api.SetVariable('tessedit_pageseg_mode', String(d.psm));
      api.SetVariable('preserve_interword_spaces', '1');
      api.SetVariable('user_defined_dpi', '300');
      if (api.SetImageFile(1, 0) === 1) throw new Error('그림을 읽지 못했습니다');
      api.Recognize(null);
      const tsv = api.GetTSVText();
      self.postMessage({ id: d.id, ok: true, tsv: tsv });
    }
  } catch (err) {
    self.postMessage({ id: d.id, ok: false, error: String((err && err.message) || err) });
  }
};

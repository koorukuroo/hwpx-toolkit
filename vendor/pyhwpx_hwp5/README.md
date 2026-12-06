# vendored: python-hwpx `hwpx.hwp5` 읽기 측 (Apache-2.0)

- 출처: [python-hwpx](https://github.com/airmang/python-hwpx) 7.1.0 (6.8.0에서 2026-12-06 갱신) — Copyright 2025-2026 airmang,
  Apache License 2.0 (`LICENSE`, `NOTICE` 참조). 원본 파일은 `# SPDX-License-Identifier: Apache-2.0` 헤더를 유지한다.
- 용도: `from-hwp`의 기본 엔진. HWP 5.0 복합 파일(DocInfo·BodyText 레코드)을 OWPML 파트
  (`header.xml`, `section<N>.xml`, `masterpage<N>.xml`, `content.hpf`, `settings.xml`, BinData)로 옮긴다.
- 가져온 모듈: binary, bodytext, cfb, controls, docinfo, fileheader, header_xml, owpml, package,
  reader, records, section_common, section_xml, shape_xml, shapes, summary.
  HWPX→HWP 쓰기 측(writer, section_writer, docinfo_writer)은 가져오지 않았다.

## hwpx-toolkit 변경점

1. **lxml 제거** — `from lxml import etree`를 `from . import _etree as etree`로 바꿨다.
   `_etree.py`는 원본이 쓰는 부분집합(`Element(nsmap=)`, `SubElement`, `tostring`, `QName`, `_Element`)을
   `xml.etree.ElementTree`로 제공한다. 직렬화는 lxml과 같은 모양을 내도록 맞췄다:
   루트에 nsmap의 모든 접두사를 선언, 텍스트의 CR은 `&#13;`, 빈 요소는 `/>`.
2. **lxml 전용 탐색 제거** — 모두 `section_xml.py`에 있고 주석 `hwpx-toolkit:`으로 표시했다.
   - `getparent()`: `_parent_of()` 탐색, 또는 `run[-1] is target`(부모가 run임을 함의)으로.
   - `getprevious()`(`_after_control`): 호출자가 넘긴 run의 자식 목록에서 앞 형제를 찾는다.
   - `iterchildren(tag)`: `findall(tag)`로. `last_page_number_place`는 (run, ctrl) 짝을 모아
     `run.remove(ctrl)`로 지운다.
3. **errors.py** — `hwpx.errors`의 `Hwp5Error`/`Hwp5ConversionWarning`/`Hwp5ConversionReport`를
   패키지 안으로 옮겼다(패키지 밖 의존 제거). 7.0부터 보고서에 `damaged`(손상 징후)가 있다.

포팅 검증: 실물 .hwp 11건에서 lxml 원본과 포팅본의 모든 XML 파트가 트리 단위로 동일했다
(`META-INF/container.rdf`의 네임스페이스 선언 위치만 다름).
7.1.0 갱신(2026-12-06): 실물 .hwp 38건에서 PyPI `python-hwpx==7.1.0`(lxml)과 포팅본의 모든 파트가
C14N 비교로 동일했다(`container.rdf` 선언 위치만 다름). 38건 모두 6.8.0 대비 header·section이 바뀌었다
(글머리표 `checkedChar`, 누름틀 `metaTag=""`, 꺾인 대각선·빈 테두리 정의, 쪽번호 위치 정리 등).

## 갱신 절차

1. 상위 릴리즈의 `hwpx/hwp5/` 읽기 측 모듈을 덮어쓴다 (`LICENSE`, `NOTICE` 포함).
2. 위 변경점 1~3을 다시 적용한다 (`grep -nE "lxml|getparent|getprevious|getnext|iterchildren" *.py`에서
   `hwpx-toolkit:` 주석 줄 말고는 비어야 한다). 편하게는 `git diff v<옛판> v<새판> -- src/hwpx/hwp5/`를
   `patch -p4`로 얹고 거부된 조각만 손으로 합친다(쓰기 측 세 파일은 빼고).
3. `python3 -m pytest tests/test_convert.py tests/test_vendor_etree.py`와 실물 코퍼스
   비교(변경점 검증과 같은 방식)를 돌린다.

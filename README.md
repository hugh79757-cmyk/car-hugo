# 자동차용품·차량 전자기기 가이드

정적 스냅샷입니다. Cloudflare Worker `car-hugo`(Static Assets)로 서빙되는 라이브 사이트에 SEO/GEO 패치를 적용했습니다.

- 배포: `wrangler deploy` (wrangler.toml [assets] directory=".")
- 재미러링 후 필수: `python3 scripts/unquote_mirror_paths.py --root . --dry-run` 으로 확인한 뒤
  `python3 scripts/unquote_mirror_paths.py --root .` 실행. URL 경로의 `%XX` 인코딩
  리터럴은 브라우저가 디코딩한 경로를 요청하므로, 남겨 두면 포스트 대신 홈이 서빙된다.

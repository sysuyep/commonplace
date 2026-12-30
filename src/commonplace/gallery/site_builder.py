"""单文件离线静态阅读馆 HTML 生成器（兼容本地浏览器、离线分享与多端预览）。"""

from __future__ import annotations

import base64
import json
import re
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from .covers import (
    _image_to_data_uri,
    _typographic_cover_svg,
    detect_valid_raster_image_mime,
    load_platform_icons_data_uris,
)

GALLERY_HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>书斋 · Commonplace</title>
  <style>
    @font-face {
      font-family: "Newsreader";
      font-style: italic;
      font-weight: 500;
      font-display: swap;
      src: url(data:font/woff2;base64,d09GMgABAAAAABEYABMAAAAAGvAAABCxAAEAAAAAAAAAAAAAAAAAAAAAAAAAAAAAGlIbg0AcKD9IVkFSdQZgP1NUQVSBCicWAFwvLhEICopoiV4LGAAwlw4BNgIkAywEIAWHDgcgGwAZUZSTWg9kGikL5+/nP/Bz+3NfLIkcgoWKVNmIshE52KiBkWOEIIzIGbxRFmB08r8/IizswAzYEG3zQBwY0WAUOp6K9xGk+kGEbUYl6iKj/1p7tfcCAA7YRukIGSPuv9vA3mZDdLkAQS8pEDgChRykLQAL3ahWklCtcBbHd9n/FptVYOYhThwvACt+70ggsHBAtbIPGBBQWSWQAHi6WkES8x8BIz7veWX1WvpG3I1uWY8Yck3tO3y3d7ESSrT8ZPBA6AjRseoM2BRNqyiGDbidMbeZ4kJDWTGdsuALDlJGPbTwDUnAkBWiAZpKsZBCjHZULI9Iib2zPKGwzZF7SUP3zx0KBKxH3rBpGkgV9wn21nKV+vBYc4Ul9AYQQipfX1MG5jDnzBlzsbkIWGKii8CZV/NgwfqbbGQSj1AeuQi52HeenvC0dMBijP9QMhrAoEQnliobC10YiYhjZVL+MDwyeKi8nMjsQ9PLP+OvEIwf4U0RSKYIpFEsJpAOzSSgnATMZhxxOLBG5tgd9Ao8wDtxhy2nsHLUBeeYr2Cm19EZK1eIm5uSNk0TDQHuMPLfdD8BpArGUaTSMsatM/hwAO5poknAOiSDDDP2B1NiLK8jAqrz8isIoIKKaUWUms0TMRwDoThPJMaeOOWcKSVbenW29A+SIx5ACIDFq/4MyWAHtonBOq5SiLCXaJNFOxLYpBM9wo2xuzUncNSqzRkzCkRwRxSmQQ8DjLk036JU1K/lhuVby1bLFstmy1ry+SQiswsS6lRRZUlWmIADiy/mEvGLKaRIYqrFwl4GJh9gIEvWNvSnI/NbBge+K5KSmNfFcf7DBw9R6MIcHBQ+k0z2tcW2JhuTeoI8+8wZ2YKb50i41Nl5S77w7NmEjCx5tmx86rlzsgVnij2g/uxZ+cJO/QT5QmPZgnPnSOiEtvKFZ1XKtf/8gX5d7LmzM2tClrwm9ERnZ0SAXu43pgXGuCUtS95UiqbiAKj/a+jyb3z3/mOysYDGfM1wZ1F/xvu364vP6uzsPH2MhINfmPZ+8YVnb728JtCOqWT8p7+p38LOzog95C4Y9lHss+djHKu4Zen1rrDB7NmllFGj2ql6Fn3t1q0kNPBYpuJ20XrXuU1n2Hdvdip6JEIc337i8ydFbUmh7a5jHNmqF89ZkOj5N80yGnVDDeHuUab2Uyw/SkVDy+SQ/yHl+wD8hWiAv7A7HwV4AgpgQSt6LwyqYKoiHyQWHXTtHvl60VTTgIWX70331Mygl+CL/eN0YKI5SHyLLKfvz87sScxtPJ2zeGjDdu6djmn5p3YVOYR9fuAnrQQOlTe0zSo0GYnJDF1SOipSsHaUbB4zbZnZwtWnRq8aiaYizcbC0dK5SRMzk6YSo2xQgR3tC1W05jcECLwO+9RQ9GFW9q0PFd0ry+XU4yDSKZSCovB44npjkcCAJCuiZUoiwoBayoY30yWtvaNH9mkejl61zVZQYFfTUiw9DwI7KxggGomjmgRIRVp/0AhOkdaAkFVRUnmciEVpKR7RRtPoWvhwu7mUsts2q61mIleusGWkqMmpROPJ6c1pbcntCRexMlvYMCo60FcYHh5vAMFXHvmGz9g9n0ENDTnKE+ebQmzMWx/Fhu6C2mSI6bMNSHvE40macBNzBUZs7CquToHEKWUnCDOneoecJiYNRgq7bJtIlcpfG49a1R00l5BTsan50vzhlt2xNci9tXfv4/A4IhwKi4lITVJ1QVcdhRM0ZXph8+hCQUv1/HxLHildI+TRonyVn8ML3ZnlpZPzjfZ4slGIsGL9UBMwM2qSqgu66iic4CnTCzsXFmRYy+bW1TfzeWi2jBvjp406+H08SRNuYu7AiI1dxdUpUE5K2QnnGSt9gu/Ep1bIqkcO2RVTjdxbe/c+Do8jwqGwGMT6VZk7c7JGDGqSXO1fusFeZO7MQUbam6RX+5eutw9AmGSzUNnEmhqzSGWmqOlki1DRxJ4as0iFUjTAFLfX6ANBIn6KhW0oFY5InKUSk0WMOGmyWMLPSy85tDDSOur9/Myr966Oz/SH+rE4LCkrVCCOQ3qSqod0V0Os2FOEQUVLuR3dczok7PKSMflDKPusyx098yRmyYh0AAAAAAMAwNy6eOoNDjJuNwAQwTQMD7Mbm4ud5bQNV4d74rxeAA6AHixwB54Cb976aDwsd+PAwPAC0SLPOzIU9QCdY8NOPcDfsQPqoPBXRABWY1whAZjjWZRnygzx8PHxITh50WzVWaAXjAIjMK0VMDgDRniHVaJ2tRGGmCKtVqtFbRUCMLdHAPY4nG2uej32f2+sW2QKmc4XSaVShMNloKi//0B33I8fP/7ifcOjk7kSiSTXgYHhtIgf/PjHR+4/eP723bt33/GR9GyREEFISdEsBYvMgtjkKH93AoEAXl564AUyHM5eXwiEt+97/XHuPhEUkdZisZitgw0mE43WbGvNAv2gH/S7WgRGreeb6+f+O3Xq1BNHMXnQAa3/+jEkphB8wnV8hjXS2cXZQc7OzgNHT0pEMzbiT7zBY7LDM3yNfdiIRr4wS61WF2WgBZtwmngKprF4hFc0leR4TESelEYlNIcSyZ6c0Y139UoSBOshRUVKB/T09Nh4j0ipjMYKHMAX+AJfsKWhIYXRaEADGtAIQVw1OTHExcVFHYP1eEJWkGE/9ov5wYN62Su67pvhJJBK5T00dqSPI/fu5cunXV1d3b1CIyOVuvGzCqfmFEyM8lEoFH0G9mVfi/xSSYlWTpuanFqghFlcNHlkSEgoygUbp+SkEEe2p6eHofcuKbPV2IRjOIZjWA0Bm3ESHehABw5ivdyU5O0sk8leXel8kK7CbuwWK8Qi26ETq0LMsMpKEKDwLUTiHDrQxE3XarU1CdiCk7iKd7BQIAWQDL9jHa9zc3PzVqsxDx14TH5KRIIevMdDXMc5/F+vpFghKucEW9EmN00Z7evrGzImOjqir5nxys6P8Qvbjz2vEM8pTkhMyi4wKdHI5LUosVI2K9nT1tbWubev2qhEgyJLHayw6n727Jmlf2JueWVlpV7j5585V4mN9ZggROIU3MVRK1OYq8Le3n5QSnlpjJOZlcv6ZcaiBbvF523DOixhS0qMcyKxE3/j1IXCd0TRW4rE5ziK1bxpmlarnRyPeViL73EDXeRGMvyPZZI5mT6urq4eY3KTsBm/oYucyRuFAymIbPE32plxMQnxaMU5vMY7PBNit/FnvZIiBKqujsICbMRWNMvS4zpCw8eM8bU1c3ahmmmzY7AC2yszXONYNVk31scnYGR8WuGMKenx0QnZRdWn+0YGTcmO9HORy+WctcuoHFPyWMWHj88fdXV1vUDfuLyi4uLi4poqFRah3kbXhxX1HqnOniQbIVmIws+lZvvRZKXzySSbAcmDqezMPC+TSb2y1RW6Bzvvxk5sQiuWVr6Mma8ojdVOq4zBAmzHMZzEj/g56yAchr4xed++b//778JEo25EYmEU2rEDHVgsmhQxcqD3WCjxo2D3puv5p24/lYoNChzcu/fjp+/M5FtG8tJdGOblnTtXVYGSV3du2yr9+nKvXt9++hHegl1/N/fgkR4qlUTKwXP6LF0/M7mNtWxDDrbk+jTyaAvVUzsdpEsMMXZ0nw5SE9VRHeWSkQRaTKuVeBuZKY+iyJd6kT3J8Qsu4AYeoEs855s4i++wE8vRoKgp803RpqYPd+j54CB2jKupLjeWBk0s0KEZW/E9/sf1PcRu4Rw+x310kydpaS6tpxN0AZ7VKfqmXsk4ChJbf+++Cpf7XW/N1r38Bifo84qrq6v1SqduwWpAWOZ80wL1AF7ga+r91ibCjHY0YhV2h0P/h/EZvmTpY0hlNNavXmGJeM5Mrf/Vq32KhLYG+1STBrYwJ75/1lSxs8ZnF/xR5C+cwHY08TPz83TZNTFYhNX4oRahmTGV16rQjm0+o3olp2ZmZWVpU9N1EwqqpPc8AgPdg3wkj6Qe4eqJ03L0OeOypuQXGiurr3RCC7GIyZ1anoCFWIWt2IsT+A7u/lscqFfisCCxF8HikV2a5GZm7Z0iShLQjPlowxJxXW3YjIvkLJBxdiLmox2LsXx92A34Fj0UXF04Jwrroft8NsvTTZOO1vjE2HTdjlW1a7ENu1ZHWY2FWIIdOMhoNIXxh2e71LzL0IpFaEP+rQ5OwpF4ec6KVZWVGIdO1cOMwziNN2RFHpSA048kP3LAMwL1JzWVkUDjqD/e4JGI2IkbeE4gEd5nzoRTOIRVaJAFznFCSYKQ4MneGBeHKTHYjhM4WDhqm1VdqaZfmHyEZ+L03JkVFRV5SXEhKTEB3MorV9NP12dpq+OxAiuKrC5oUD18K1+T6OM5olCFtWjoW5YRPmK4h1fcBIPBMC4jPkqtr8zfc8JsgfF006SlLJ73zX/ARfyKvYWzb8R6rMUKaW6e2kSW0aaK3orFeOguPCA/v62HrBsFlEOOMQGHcY2cyRfvygVPcRxtosk+Tk5OXpokLMAqHMH/uIkHmSzDCD9hF1rFMydmpqenm3A1ZZHp+IRWcnXG8SH2Zk4RGp5mUmEd9ttrNIlRyqhE9aRJk6YXFM2YPkVz9Oc3OHdGgcFgSPbufnTvfldXF+ebcfeZtV+MTqebVjQ92tPq06dPz5AmxLj/NLZhExZS5kAzx4ikfdNVaMZu7to1GjU7Ft/jGk7hdzXPLr7E797vZ6/FFfwHJ2fGTTbk5+enYAmO4G88gYV44mAmeIDL+A8d2IAWqq5UopFu2D23Q7DxGR6enZ2ZOdLxhnMXLloVGtHAzDZNS0EL1uNrXMVLUlAE3nEwOeMF/sAJNJERStIJVtyAsZGjQ0NDw+J003N+WRB/jNRkX6HPSNVoZlSpVFUzaqWhLhUNaEdTRJLbxrzH8QV2oA3rY7SHVk6vDXGVmOHv2Nu2cXJ1dXXtZd83TDfTZDLVKdE0YHZZ3qQ0df9+vR1c+Z433iH+ff29+Pu8e1jK1Pzc/NioyXNjsRwbsQ5b1FNoEU0d2b9vtxOUaBZkN972vHt+8+ZNS2BuIjahA5/jiPjKh7APO7ARayX+Dh4jVKoRHoXRMF8J8CrGd2K3bUxOytxYbA9d+NLQxkwZ6mjGgLAjv1Z6/nnXkYF/T7ENfy1hxf9VSi/dSds5Mv5hSe5+wn/Bf/MbJIH5SkV+98yOv21JtqzlvxD/x+ghn66cvY8c+gLgVVjF/g1H5gaGsTIMY+Rw4G8jlPNEKFuFMPaZJZnBdnLoiBeOOY54+GMmmZOi3kFPZsEEf/oBH3e8A4JZqGlGMIcwCg7m4UaKYBGG43qwDYZif7Ad+qEtyB5uqFDpZxvPBxn0XtDCcpzN9YnXRXKeCPhNkEdCsBwShAXbwgqBKQq8Hf3YKTCgGuUogwHTkAMDypCACkxDEQqgRwCSYUAOClCJmbPeRiAURlQgBMNHpGyuQSM0znZHOtA6oFlw9ALkIR8VBCu6W1okk0R3cjSTobMRYQhCEMorWhkKNn7/5QhEOQpQhECUoAx5CIIGsVCTxZQXkqwFODCdDpJpJSi2fnICEYxgDGG3uu7Jms/8UzEaWqRBg2iM5raUsmshbJpHoQRG1GYZ8UO1O0IR3Lsw7shAPgxwJ6NabF6CGTBAb0JViP7ArD5cOdzh7RstDwW7rl6J6QiEHiWYiaAyErjnoJJkrQyVtTDCUFikVdXnN6mf5Slg2dRUSAA=) format("woff2");
    }

    :root {
      --bg: #eceff3;
      --bg-subtle: #e1e6ee;
      --paper: #ffffff;
      --paper-soft: #f6f8fb;
      --paper-wash: #f4f6f9;
      --ink: #171b22;
      --ink-body: #252c37;
      --ink-2: #4a5260;
      --ink-3: #768091;
      --line: rgba(23, 27, 34, 0.085);
      --line-strong: rgba(23, 27, 34, 0.15);
      --accent: #1e4b7a;
      --accent-soft: rgba(30, 75, 122, 0.085);

      --rel-origin: #525d6d;
      --rel-origin-soft: rgba(82, 93, 109, 0.11);
      --rel-extend: #1e4b7a;
      --rel-extend-soft: rgba(30, 75, 122, 0.1);
      --rel-revise: #945b1e;
      --rel-revise-soft: rgba(148, 91, 30, 0.11);
      --rel-parallel: #1d6952;
      --rel-parallel-soft: rgba(29, 105, 82, 0.1);
      --rel-counter: #983636;
      --rel-counter-soft: rgba(152, 54, 54, 0.1);

      --m-ink: #1e4b7a;
      --m-shade: #1e4b7a;
      --m-page: #ffffff;
      --m-glow: #e4a138;

      --serif: "Noto Serif SC", "Source Han Serif SC", "Songti SC", "STSong", Georgia, serif;
      --en-serif: Georgia, "Times New Roman", "Noto Serif SC", serif;
      --sans: "Noto Sans SC", "PingFang SC", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      --shadow-card: 0 1px 2px rgba(23, 27, 34, 0.04), 0 8px 22px -10px rgba(23, 27, 34, 0.08);
      --shadow-sheet: 0 1px 2px rgba(20, 25, 32, 0.04), 0 8px 24px -12px rgba(20, 25, 32, 0.08);
      --shadow-lift: 0 4px 12px -2px rgba(30, 75, 122, 0.12), 0 14px 28px -10px rgba(23, 27, 34, 0.13);
      --shadow-book: 0 14px 28px rgba(15, 20, 30, 0.28), 0 4px 10px rgba(15, 20, 30, 0.16);
      --ease: cubic-bezier(0.22, 1, 0.36, 1);
    }

    *, *::before, *::after { box-sizing: border-box; }

    html, body {
      margin: 0;
      padding: 0;
      background: var(--bg);
      color: var(--ink);
      font-family: var(--sans);
      line-height: 1.65;
      -webkit-font-smoothing: antialiased;
      overflow-x: hidden;
    }

    a { color: inherit; text-decoration: none; }
    button { font-family: inherit; color: inherit; }
    .tabular { font-variant-numeric: tabular-nums; }

    /* 顶部导航栏 */
    .topbar {
      position: sticky;
      top: 0;
      z-index: 40;
      background: rgba(236, 239, 243, 0.88);
      backdrop-filter: blur(18px);
      -webkit-backdrop-filter: blur(18px);
      border-bottom: 1px solid var(--line);
    }

    .topbar-inner {
      max-width: 1180px;
      margin: 0 auto;
      height: 62px;
      padding: 0 32px;
      display: grid;
      grid-template-columns: 1fr auto 1fr;
      align-items: center;
      gap: 16px;
    }

    .brand-group {
      display: inline-flex;
      align-items: center;
      gap: 10px;
      min-width: 0;
    }

    .brand {
      display: inline-flex;
      align-items: center;
      gap: 9px;
      cursor: pointer;
      background: none;
      border: none;
      padding: 4px 2px;
      text-align: left;
      flex-shrink: 0;
    }

    .brand-title {
      font-family: var(--serif);
      font-size: 18.5px;
      font-weight: 700;
      letter-spacing: 0.09em;
      color: var(--ink);
    }

    .brand-divider {
      color: var(--ink-3);
      font-size: 14px;
      opacity: 0.65;
      line-height: 1;
    }

    .brand-wordmark {
      font-family: "Newsreader", Georgia, serif;
      font-style: italic;
      font-weight: 500;
      font-size: 17px;
      letter-spacing: 0.01em;
      color: var(--accent);
      line-height: 1;
      padding-top: 1px;
    }

    @media (max-width: 780px) {
      .brand-divider, .brand-wordmark { display: none; }
    }

    .nav {
      display: flex;
      align-items: center;
      gap: 34px;
      height: 100%;
    }

    .nav-tab {
      position: relative;
      height: 62px;
      padding: 0 4px;
      background: none;
      border: none;
      cursor: pointer;
      font-family: var(--serif);
      font-size: 15.5px;
      font-weight: 500;
      letter-spacing: 0.06em;
      color: var(--ink-3);
      display: inline-flex;
      align-items: center;
      white-space: nowrap;
      transition: color 200ms var(--ease);
    }

    .nav-tab:hover { color: var(--ink); }

    .nav-tab.active {
      color: var(--ink);
      font-weight: 600;
    }

    .nav-tab.active::after {
      content: "";
      position: absolute;
      left: 0;
      right: 0;
      bottom: 0;
      height: 2px;
      background: var(--accent);
      border-radius: 2px 2px 0 0;
    }

    .topbar-meta {
      justify-self: end;
      font-size: 12.5px;
      color: var(--ink-3);
      display: inline-flex;
      align-items: center;
      gap: 10px;
      white-space: nowrap;
    }

    .source-pill {
      display: inline-flex;
      align-items: center;
      gap: 7px;
      max-width: 240px;
      padding: 5px 12px;
      border-radius: 999px;
      border: 1px solid var(--line);
      background: rgba(255, 255, 255, 0.72);
      color: var(--ink-2);
      font-size: 12px;
    }

    .source-trigger-label {
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }

    .sync-dot {
      width: 6px;
      height: 6px;
      border-radius: 50%;
      background: #2e7d57;
      display: inline-block;
      flex-shrink: 0;
    }

    /* 主舞台 */
    .stage {
      max-width: 1180px;
      margin: 0 auto;
      padding: 28px 32px 84px;
    }

    .page-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
      flex-wrap: wrap;
      margin-bottom: 24px;
    }

    .page-heading-group {
      display: flex;
      align-items: baseline;
      gap: 14px;
    }

    .page-title {
      margin: 0;
      font-family: var(--serif);
      font-size: 28px;
      font-weight: 700;
      letter-spacing: 0.04em;
      line-height: 1.25;
      color: var(--ink);
    }

    .page-count {
      font-size: 13.5px;
      color: var(--ink-3);
    }

    /* 真实书封容器 */
    .book-cover-frame {
      position: relative;
      border-radius: 3px 6px 6px 3px;
      overflow: hidden;
      background: #d8dde4;
      box-shadow: var(--shadow-book);
      flex-shrink: 0;
      transition: transform 380ms var(--ease), box-shadow 380ms var(--ease);
    }

    .book-cover-frame::after {
      content: "";
      position: absolute;
      inset: 0;
      pointer-events: none;
      background: linear-gradient(
        90deg,
        rgba(255, 255, 255, 0.28) 0%,
        rgba(0, 0, 0, 0.16) 3.5%,
        rgba(255, 255, 255, 0.14) 6%,
        transparent 14%,
        transparent 94%,
        rgba(0, 0, 0, 0.09) 100%
      );
      border-radius: inherit;
    }

    .book-cover-frame img {
      width: 100%;
      height: 100%;
      object-fit: cover;
      display: block;
      pointer-events: none;
      user-select: none;
    }

    /* 书架：两行独立筛选 + 单列彩韵书架（多册 GPU 弹簧微倾堆叠 / 少册完整展开） */
    .shelf-wrap {
      max-width: 920px;
      margin: 0 auto;
    }

    .filter-panel {
      display: flex;
      flex-direction: column;
      gap: 10px;
      margin-bottom: 22px;
    }

    .filter-row {
      display: grid;
      grid-template-columns: 44px minmax(0, 1fr) auto;
      align-items: center;
      gap: 10px;
    }

    .filter-axis-label {
      font-size: 12px;
      font-weight: 600;
      color: var(--ink-3);
      letter-spacing: 0.04em;
      white-space: nowrap;
    }

    .filter-chips {
      display: flex;
      align-items: center;
      gap: 7px;
      flex-wrap: wrap;
    }

    .f-chip {
      appearance: none;
      border: 1px solid var(--line);
      background: var(--paper);
      color: var(--ink-2);
      border-radius: 999px;
      padding: 4px 13px;
      font-size: 12.5px;
      font-weight: 500;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 5px;
      white-space: nowrap;
      box-shadow: 0 1px 2px rgba(23, 27, 34, 0.03);
      transition: all 160ms var(--ease);
    }

    .f-chip:hover {
      border-color: rgba(30, 75, 122, 0.45);
      color: var(--accent);
    }

    .f-chip.is-active {
      background: var(--accent);
      border-color: var(--accent);
      color: #ffffff;
      box-shadow: 0 2px 8px rgba(30, 75, 122, 0.22);
    }

    .f-chip-num {
      font-size: 11px;
      opacity: 0.68;
    }

    .f-chip.is-active .f-chip-num {
      opacity: 0.9;
    }

    .month-substrip {
      margin-left: 54px;
      display: flex;
      align-items: center;
      gap: 6px;
      flex-wrap: wrap;
    }

    .m-chip {
      appearance: none;
      border: 1px solid var(--line);
      background: rgba(255, 255, 255, 0.58);
      color: var(--ink-2);
      border-radius: 999px;
      padding: 3px 11px;
      font-size: 12px;
      font-weight: 500;
      display: inline-flex;
      align-items: center;
      gap: 5px;
      white-space: nowrap;
      cursor: pointer;
      transition: all 150ms var(--ease);
    }

    .m-chip:hover {
      background: var(--paper);
      border-color: rgba(30, 75, 122, 0.35);
      color: var(--ink);
    }

    .m-chip.is-active {
      background: var(--accent-soft);
      border-color: rgba(30, 75, 122, 0.28);
      color: var(--accent);
      font-weight: 600;
    }

    .m-chip-num {
      font-size: 11px;
      font-weight: 400;
      color: var(--ink-3);
      opacity: 0.85;
    }

    .m-chip.is-active .m-chip-num {
      color: var(--accent);
      opacity: 0.92;
    }

    .filter-row-right {
      display: inline-flex;
      align-items: center;
      gap: 10px;
    }

    .layout-mini-toggle {
      display: inline-flex;
      align-items: center;
      padding: 2px;
      border-radius: 999px;
      background: rgba(255, 255, 255, 0.72);
      border: 1px solid var(--line);
      gap: 2px;
    }

    .layout-mini-btn {
      appearance: none;
      border: none;
      background: transparent;
      color: var(--ink-3);
      font-size: 11.5px;
      font-weight: 500;
      padding: 3px 10px;
      border-radius: 999px;
      cursor: pointer;
      white-space: nowrap;
      transition: all 160ms var(--ease);
    }

    .layout-mini-btn.is-active {
      background: var(--paper);
      color: var(--ink);
      font-weight: 600;
      box-shadow: 0 1px 2px rgba(23, 27, 34, 0.08);
    }

    .ribbon-list {
      position: relative;
      display: flex;
      flex-direction: column;
      gap: 18px;
    }

    .ribbon-list.is-stacked {
      display: block;
      perspective: 1400px;
      user-select: none;
    }

    /* 书架卡片：单层零滤镜通透液态玻璃（曲面折光 + 底部回折光 + 同色系 1px 晶透细棱，杜绝滚动合成层丢帧） */
    .ribbon-card {
      position: relative;
      display: grid;
      grid-template-columns: minmax(0, 1fr) 124px;
      align-items: center;
      gap: 36px;
      padding: 24px 40px 24px 36px;
      border-radius: 18px;
      border: none;
      background:
        radial-gradient(
          ellipse 88% 56% at 50% 8%,
          rgba(var(--ribbon-tint, 215, 228, 248), 0.24) 0%,
          rgba(var(--ribbon-tint, 215, 228, 248), 0.08) 42%,
          transparent 72%
        ),
        radial-gradient(
          ellipse 74% 38% at 50% 106%,
          rgba(var(--ribbon-tint, 215, 228, 248), 0.26) 0%,
          transparent 64%
        ),
        radial-gradient(
          ellipse 52% 84% at 18% 44%,
          rgba(var(--ribbon-tint, 215, 228, 248), 0.09) 0%,
          transparent 72%
        ),
        linear-gradient(
          172deg,
          rgb(var(--ribbon-mid)) 0%,
          rgb(var(--ribbon-mid)) 16%,
          rgb(var(--ribbon-deep)) 100%
        );
      overflow: hidden;
      cursor: pointer;
      text-align: left;
      width: 100%;
      color: #ffffff;
      box-shadow:
        inset 0 1px 0 rgba(var(--ribbon-tint, 215, 228, 248), 0.3),
        inset 0 -1px 0 rgba(var(--ribbon-tint, 215, 228, 248), 0.16),
        inset 0 0 0 1px rgba(var(--ribbon-tint, 215, 228, 248), 0.14),
        0 -4px 12px rgba(var(--ribbon-deep), 0.14),
        0 12px 24px -8px rgba(var(--ribbon-mid), 0.38);
      transform-origin: center top;
    }

    .ribbon-list:not(.is-stacked) .ribbon-card {
      transition: transform 240ms var(--ease), box-shadow 240ms var(--ease);
    }

    .ribbon-list:not(.is-stacked) .ribbon-card:hover {
      transform: translateY(-3px);
      box-shadow:
        inset 0 1px 0 rgba(var(--ribbon-tint, 215, 228, 248), 0.36),
        inset 0 -1px 0 rgba(var(--ribbon-tint, 215, 228, 248), 0.22),
        inset 0 0 0 1px rgba(var(--ribbon-tint, 215, 228, 248), 0.18),
        0 20px 38px -10px rgba(var(--ribbon-mid), 0.44),
        0 6px 14px rgba(var(--ribbon-deep), 0.16);
    }

    .ribbon-list:not(.is-stacked) .ribbon-card:hover .book-cover-frame {
      transform: translateY(-4px) scale(1.03);
    }

    .ribbon-list.is-stacked .ribbon-card {
      position: absolute;
      top: 0;
      left: 0;
      right: 0;
      min-height: 204px;
      align-items: start;
      padding: 18px 40px 22px 36px;
      box-shadow:
        inset 0 1px 0 rgba(var(--ribbon-tint, 215, 228, 248), 0.34),
        inset 0 -1px 0 rgba(var(--ribbon-tint, 215, 228, 248), 0.16),
        inset 0 0 0 1px rgba(var(--ribbon-tint, 215, 228, 248), 0.15),
        0 -8px 20px rgba(15, 22, 34, 0.22),
        0 14px 28px -6px rgba(var(--ribbon-mid), 0.38);
    }

    .ribbon-list.is-stacked.is-animating .ribbon-card {
      will-change: transform;
    }

    .ribbon-list.is-stacked .ribbon-eyebrow {
      margin-bottom: 6px;
      line-height: 1.35;
    }

    .ribbon-list.is-stacked .ribbon-title-row {
      margin-bottom: 8px;
      gap: 6px 14px;
    }

    .ribbon-list.is-stacked .ribbon-title {
      font-size: 24px;
      line-height: 1.28;
    }

    .ribbon-list.is-stacked .ribbon-card.is-active-card {
      box-shadow:
        inset 0 1px 0 rgba(var(--ribbon-tint, 215, 228, 248), 0.38),
        inset 0 -1px 0 rgba(var(--ribbon-tint, 215, 228, 248), 0.22),
        inset 0 0 0 1px rgba(var(--ribbon-tint, 215, 228, 248), 0.2),
        0 22px 40px -10px rgba(var(--ribbon-mid), 0.46),
        0 6px 14px rgba(var(--ribbon-deep), 0.16);
    }

    .ribbon-theme-pill {
      padding: 1px 9px;
      border-radius: 999px;
      font-size: 11px;
      background: rgba(255, 255, 255, 0.16);
      border: 1px solid rgba(255, 255, 255, 0.24);
      color: rgba(255, 255, 255, 0.96);
    }

    .ribbon-wm {
      position: absolute;
      inset: 0;
      z-index: 1;
      pointer-events: none;
      overflow: hidden;
    }

    .ribbon-wm::before {
      content: "";
      position: absolute;
      inset: -6% -2%;
      background-image: var(--wm-img);
      background-size: cover;
      background-position: 70% 34%;
      opacity: 0.16;
    }

    .ribbon-wm::after {
      content: "";
      position: absolute;
      inset: 0;
      background:
        radial-gradient(
          ellipse 88% 56% at 50% 8%,
          rgba(var(--ribbon-tint, 215, 228, 248), 0.2) 0%,
          rgba(var(--ribbon-tint, 215, 228, 248), 0.06) 42%,
          transparent 72%
        ),
        radial-gradient(
          ellipse 74% 38% at 50% 106%,
          rgba(var(--ribbon-tint, 215, 228, 248), 0.22) 0%,
          transparent 64%
        ),
        linear-gradient(
          102deg,
          rgba(var(--ribbon-mid), 0.9) 0%,
          rgba(var(--ribbon-mid), 0.64) 40%,
          rgba(var(--ribbon-deep), 0.1) 76%,
          rgba(var(--ribbon-deep), 0.18) 100%
        );
    }

    .ribbon-glare {
      display: none;
      position: absolute;
      inset: 0;
      pointer-events: none;
      z-index: 2;
      background: radial-gradient(
        320px circle at var(--mx, 44%) var(--my, 28%),
        rgba(var(--ribbon-tint, 215, 228, 248), 0.22) 0%,
        rgba(var(--ribbon-tint, 215, 228, 248), 0.06) 44%,
        transparent 70%
      );
    }

    .ribbon-card:hover .ribbon-glare,
    .ribbon-card.is-active-card .ribbon-glare {
      display: block;
    }

    .ribbon-content {
      position: relative;
      z-index: 4;
      min-width: 0;
      color: #ffffff;
    }

    .ribbon-eyebrow {
      display: flex;
      align-items: center;
      gap: 9px;
      font-size: 12.5px;
      color: rgba(255, 255, 255, 0.84);
      margin-bottom: 10px;
      flex-wrap: wrap;
      letter-spacing: 0.02em;
    }

    .ribbon-title-row {
      display: flex;
      align-items: baseline;
      gap: 14px;
      flex-wrap: wrap;
      margin-bottom: 10px;
    }

    .ribbon-title {
      margin: 0;
      font-family: var(--serif);
      font-size: 26px;
      font-weight: 700;
      line-height: 1.28;
      color: #ffffff;
      letter-spacing: 0.03em;
      text-shadow: 0 1px 8px rgba(10, 15, 24, 0.18);
    }

    .ribbon-author {
      font-family: var(--serif);
      font-size: 14.5px;
      color: rgba(255, 255, 255, 0.86);
    }

    .ribbon-liner {
      margin: 0;
      font-family: var(--serif);
      font-size: 15px;
      line-height: 1.78;
      color: rgba(255, 255, 255, 0.92);
      max-width: 640px;
      display: -webkit-box;
      -webkit-line-clamp: 2;
      -webkit-box-orient: vertical;
      overflow: hidden;
    }

    .ribbon-cover-wrap {
      position: relative;
      z-index: 4;
      display: flex;
      justify-content: flex-end;
    }

    .ribbon-cover {
      width: 104px;
      height: 150px;
      margin-top: 2px;
      box-shadow:
        0 6px 14px rgba(10, 18, 30, 0.16),
        0 1px 4px rgba(10, 18, 30, 0.1),
        0 0 0 1px rgba(var(--ribbon-tint, 215, 228, 248), 0.3);
    }

    /* 单书阅读页 */
    .reader-wrap {
      max-width: 820px;
      margin: 0 auto;
    }

    .reader-nav-bar {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
      flex-wrap: wrap;
      margin-bottom: 20px;
    }

    .back-link {
      appearance: none;
      border: none;
      background: transparent;
      padding: 6px 2px;
      font-size: 14px;
      color: var(--ink-2);
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 6px;
      transition: color 180ms var(--ease);
    }

    .back-link:hover { color: var(--ink); }

    .reader-source-links {
      display: flex;
      align-items: center;
      gap: 10px;
      font-size: 12.5px;
      color: var(--ink-3);
      flex-wrap: wrap;
    }

    .ext-link {
      color: var(--accent);
      font-weight: 500;
      display: inline-flex;
      align-items: center;
      gap: 4px;
    }

    .ext-link:hover { text-decoration: underline; }

    .reading-sheet {
      background: var(--paper);
      border: 1px solid var(--line);
      border-radius: 18px;
      overflow: hidden;
      box-shadow: var(--shadow-card);
    }

    .book-masthead {
      position: relative;
      display: grid;
      grid-template-columns: 126px minmax(0, 1fr);
      gap: 30px;
      align-items: center;
      padding: 38px 54px 34px;
      overflow: hidden;
      border-bottom: 1px solid var(--line);
      background: var(--card-tint);
    }

    .masthead-bg {
      position: absolute;
      inset: -24px;
      background-size: cover;
      background-position: 20% 45%;
      filter: blur(26px) saturate(1.3);
      opacity: 0.42;
      pointer-events: none;
    }

    .masthead-veil {
      position: absolute;
      inset: 0;
      background: linear-gradient(
        108deg,
        rgba(var(--card-rgb), 0.72) 0%,
        rgba(255, 255, 255, 0.86) 52%,
        rgba(255, 255, 255, 0.94) 100%
      );
      pointer-events: none;
    }

    .masthead-cover {
      position: relative;
      z-index: 2;
      width: 126px;
      height: 182px;
    }

    .masthead-info {
      position: relative;
      z-index: 2;
      min-width: 0;
    }

    .masthead-title {
      margin: 0;
      font-family: var(--serif);
      font-size: 32px;
      font-weight: 700;
      line-height: 1.24;
      color: var(--ink);
    }

    .masthead-sub {
      margin: 6px 0 0;
      font-family: var(--serif);
      font-size: 15.5px;
      color: var(--ink-2);
    }

    .masthead-meta {
      margin-top: 14px;
      font-size: 13px;
      color: var(--ink-3);
      display: flex;
      flex-wrap: wrap;
      gap: 6px 16px;
    }

    .masthead-bridge {
      margin-top: 16px;
      display: flex;
      align-items: center;
      gap: 12px;
      flex-wrap: wrap;
    }

    .subtle-chip {
      appearance: none;
      border: 1px solid var(--line-strong);
      background: rgba(255, 255, 255, 0.88);
      border-radius: 999px;
      padding: 6px 15px;
      font-size: 12.5px;
      font-weight: 500;
      color: var(--accent);
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 6px;
      transition: background 180ms var(--ease), border-color 180ms var(--ease);
    }

    .subtle-chip:hover {
      background: var(--accent-soft);
      border-color: rgba(30, 75, 122, 0.35);
    }

    .sheet-body { padding: 6px 54px 56px; }

    .sheet-tabs {
      display: flex;
      align-items: center;
      gap: 28px;
      border-bottom: 1px solid var(--line);
      margin: 14px 0 34px;
    }

    .sheet-tab {
      position: relative;
      appearance: none;
      border: none;
      background: none;
      padding: 12px 2px;
      font-family: var(--serif);
      font-size: 15px;
      font-weight: 500;
      color: var(--ink-3);
      cursor: pointer;
      transition: color 180ms var(--ease);
    }

    .sheet-tab:hover { color: var(--ink); }

    .sheet-tab.active {
      color: var(--ink);
      font-weight: 600;
    }

    .sheet-tab.active::after {
      content: "";
      position: absolute;
      left: 0;
      right: 0;
      bottom: -1px;
      height: 2px;
      background: var(--accent);
    }

    .essay-lead {
      margin-bottom: 36px;
      padding-bottom: 30px;
      border-bottom: 1px solid var(--line);
    }

    .section-kicker {
      font-size: 12px;
      letter-spacing: 0.12em;
      color: var(--ink-3);
      margin-bottom: 12px;
    }

    .essay-p {
      margin: 0 0 18px;
      font-family: var(--serif);
      font-size: 16.5px;
      line-height: 1.96;
      color: var(--ink);
      text-align: justify;
    }

    .essay-p:last-child { margin-bottom: 0; }
    .essay-section { margin-bottom: 42px; }
    .essay-section:last-child { margin-bottom: 0; }

    .research-section {
      margin-top: 40px;
      padding-top: 32px;
      border-top: 1px solid var(--line);
    }

    .research-head {
      display: flex;
      align-items: baseline;
      padding-bottom: 10px;
      margin-bottom: 20px;
      border-bottom: 1px solid var(--line-strong);
    }

    .research-title {
      margin: 0;
      font-family: var(--serif);
      font-size: 21px;
      font-weight: 700;
      line-height: 1.38;
      color: var(--ink);
      letter-spacing: 0.02em;
    }

    .research-body {
      display: flex;
      flex-direction: column;
      gap: 14px;
    }

    .research-h3 {
      margin: 10px 0 2px;
      font-family: var(--serif);
      font-size: 17px;
      font-weight: 700;
      line-height: 1.45;
      color: var(--ink);
    }

    .research-h4 {
      margin: 6px 0 0;
      font-family: var(--serif);
      font-size: 15.5px;
      font-weight: 600;
      line-height: 1.5;
      color: var(--ink-2);
    }

    .research-body .essay-p {
      margin: 0;
      font-family: var(--serif);
      font-size: 15.5px;
      line-height: 1.92;
      color: var(--ink-body);
    }

    .research-list {
      margin: 0;
      padding-left: 22px;
      display: flex;
      flex-direction: column;
      gap: 8px;
      font-family: var(--serif);
      font-size: 15.5px;
      line-height: 1.86;
      color: var(--ink-body);
    }

    .research-quote {
      margin: 2px 0;
      padding: 14px 18px;
      background: var(--paper-wash);
      border: 1px solid var(--line);
      border-radius: 10px;
      font-family: var(--serif);
      font-size: 15px;
      line-height: 1.84;
      color: var(--ink-2);
    }

    .research-quote p { margin: 0; }
    .research-quote p + p { margin-top: 8px; }

    .research-code {
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      font-size: 13px;
      padding: 1px 6px;
      border-radius: 4px;
      background: var(--paper-wash);
      border: 1px solid var(--line);
      color: var(--ink);
    }

    .research-link {
      color: var(--accent);
      text-decoration: underline;
      text-underline-offset: 3px;
    }

    .research-hr {
      border: none;
      border-top: 1px solid var(--line);
      margin: 6px 0;
    }

    .essay-h2 {
      margin: 0 0 18px;
      font-family: var(--serif);
      font-size: 21px;
      font-weight: 700;
      line-height: 1.4;
      color: var(--ink);
      display: flex;
      align-items: baseline;
      gap: 12px;
    }

    .essay-num {
      font-family: var(--serif);
      font-size: 14px;
      font-weight: 600;
      color: var(--accent);
      letter-spacing: 0.06em;
      flex-shrink: 0;
    }

    .quote-card {
      margin: 0 0 22px;
      padding: 20px 26px;
      background: var(--paper-wash);
      border-radius: 10px;
    }

    .quote-mark {
      font-family: Georgia, serif;
      font-size: 28px;
      line-height: 0.7;
      color: var(--accent);
      opacity: 0.45;
      display: block;
      margin-bottom: 6px;
    }

    .quote-text {
      margin: 0;
      font-family: var(--serif);
      font-size: 15.5px;
      line-height: 1.88;
      color: var(--ink);
    }

    .quote-src {
      margin-top: 10px;
      font-size: 12.5px;
      color: var(--ink-3);
    }

    .hl-list { display: flex; flex-direction: column; gap: 24px; }

    .hl-item {
      padding-bottom: 24px;
      border-bottom: 1px solid var(--line);
    }

    .hl-item:last-child { padding-bottom: 0; border-bottom: none; }
    .hl-ch { font-size: 12px; color: var(--ink-3); margin-bottom: 8px; }

    .hl-quote {
      margin: 0;
      font-family: var(--serif);
      font-size: 16px;
      line-height: 1.88;
      color: var(--ink);
    }

    .hl-thought {
      margin: 10px 0 0;
      font-size: 14px;
      line-height: 1.75;
      color: var(--ink-2);
    }

    .hl-empty {
      padding: 28px 0;
      font-family: var(--serif);
      font-size: 14.5px;
      color: var(--ink-3);
      text-align: center;
    }

    /* 主题阅读：左侧可折叠分组主题目录 + 右侧专注阅读纸面 */
    .thematic-layout {
      display: grid;
      grid-template-columns: 248px minmax(0, 1fr);
      gap: 26px;
      align-items: start;
      transition: grid-template-columns 220ms var(--ease);
    }

    .thematic-layout.is-rail-collapsed {
      grid-template-columns: minmax(0, 1fr);
    }

    .thematic-layout.is-rail-collapsed .topic-sidebar { display: none; }

    .thematic-layout.is-rail-collapsed .reading-column {
      max-width: 900px;
      width: 100%;
      margin: 0 auto;
    }

    .topic-sidebar {
      position: sticky;
      top: 78px;
      max-height: calc(100vh - 96px);
      display: flex;
      flex-direction: column;
      gap: 10px;
    }

    .sidebar-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      padding: 2px 4px;
    }

    .sidebar-title-wrap {
      display: inline-flex;
      align-items: baseline;
      gap: 8px;
    }

    .sidebar-title {
      margin: 0;
      font-family: var(--sans);
      font-size: 16px;
      font-weight: 600;
      color: var(--ink);
      letter-spacing: 0.02em;
    }

    .rail-toggle-btn {
      appearance: none;
      border: 1px solid transparent;
      background: transparent;
      color: var(--ink-3);
      width: 28px;
      height: 28px;
      border-radius: 7px;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
      transition: background 150ms var(--ease), color 150ms var(--ease), border-color 150ms var(--ease);
    }

    .rail-toggle-btn:hover {
      background: rgba(255, 255, 255, 0.8);
      border-color: var(--line);
      color: var(--ink);
    }

    .sidebar-search-wrap { position: relative; padding: 0 2px; }

    .sidebar-search-icon {
      position: absolute;
      left: 11px;
      top: 50%;
      transform: translateY(-50%);
      color: var(--ink-3);
      pointer-events: none;
    }

    .sidebar-search {
      width: 100%;
      border: 1px solid var(--line);
      background: rgba(255, 255, 255, 0.76);
      border-radius: 9px;
      padding: 7px 10px 7px 31px;
      font-size: 12.5px;
      color: var(--ink);
      outline: none;
      transition: background 160ms var(--ease), border-color 160ms var(--ease);
    }

    .sidebar-search::placeholder { color: var(--ink-3); }
    .sidebar-search:focus { background: var(--paper); border-color: rgba(30, 75, 122, 0.45); }

    .sidebar-list {
      overflow-y: auto;
      padding: 2px 4px 16px 2px;
      display: flex;
      flex-direction: column;
      gap: 4px;
      scrollbar-width: thin;
      scrollbar-color: rgba(20, 25, 32, 0.16) transparent;
    }

    .sidebar-group { display: flex; flex-direction: column; }

    .sidebar-group-toggle {
      appearance: none;
      border: none;
      background: transparent;
      width: 100%;
      padding: 7px 8px;
      border-radius: 8px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      cursor: pointer;
      color: var(--ink-2);
      transition: background 140ms var(--ease), color 140ms var(--ease);
    }

    .sidebar-group-toggle:hover { background: rgba(255, 255, 255, 0.55); color: var(--ink); }

    .sidebar-group-left {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      min-width: 0;
    }

    .group-chevron {
      width: 14px;
      height: 14px;
      color: var(--ink-3);
      flex-shrink: 0;
      transition: transform 180ms var(--ease);
    }

    .sidebar-group.is-open .group-chevron { transform: rotate(90deg); }

    .sidebar-group-label {
      font-size: 12.5px;
      font-weight: 600;
      letter-spacing: 0.03em;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }

    .sidebar-group-cnt { font-size: 11.5px; color: var(--ink-3); flex-shrink: 0; }

    .sidebar-group-items {
      display: flex;
      flex-direction: column;
      gap: 2px;
      padding: 2px 0 6px 14px;
    }

    .sidebar-group-items[hidden] { display: none; }

    .sidebar-item {
      appearance: none;
      border: none;
      background: transparent;
      border-radius: 8px;
      padding: 6.5px 10px;
      text-align: left;
      cursor: pointer;
      display: flex;
      align-items: center;
      color: var(--ink-2);
      transition: background 140ms var(--ease), color 140ms var(--ease);
    }

    .sidebar-item:hover { background: rgba(255, 255, 255, 0.65); color: var(--ink); }

    .sidebar-item.is-active {
      background: var(--paper);
      color: var(--accent);
      box-shadow: 0 1px 2px rgba(20, 25, 32, 0.06);
    }

    .sidebar-item-name {
      font-size: 13px;
      font-weight: 500;
      line-height: 1.4;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }

    .sidebar-item.is-active .sidebar-item-name { font-weight: 600; }

    .sidebar-empty { padding: 18px 8px; font-size: 12.5px; color: var(--ink-3); text-align: center; }

    .reading-column { min-width: 0; }

    .reading-rail-bar {
      display: none;
      align-items: center;
      justify-content: space-between;
      margin-bottom: 10px;
    }

    .thematic-layout.is-rail-collapsed .reading-rail-bar { display: flex; }

    .open-rail-btn {
      appearance: none;
      border: 1px solid var(--line-strong);
      background: var(--paper);
      color: var(--ink-2);
      border-radius: 9px;
      padding: 5px 12px;
      font-size: 12.5px;
      font-weight: 500;
      display: inline-flex;
      align-items: center;
      gap: 7px;
      cursor: pointer;
      transition: border-color 150ms var(--ease), color 150ms var(--ease);
    }

    .open-rail-btn:hover { border-color: var(--accent); color: var(--accent); }

    .drawer-backdrop {
      position: fixed;
      inset: 0;
      z-index: 80;
      background: rgba(16, 21, 29, 0.36);
      backdrop-filter: blur(4px);
      -webkit-backdrop-filter: blur(4px);
      display: flex;
    }

    .drawer-backdrop[hidden] { display: none; }

    .drawer-panel {
      width: min(300px, 84vw);
      height: 100%;
      background: var(--bg);
      border-right: 1px solid var(--line-strong);
      padding: 18px 14px;
      display: flex;
      flex-direction: column;
      gap: 10px;
      box-shadow: 16px 0 40px rgba(15, 20, 30, 0.16);
    }

    .topic-hero {
      position: relative;
      text-align: center;
      padding: 18px 44px 18px;
      border-bottom: 1px solid var(--line);
      background: linear-gradient(180deg, #f5f7fa 0%, #ffffff 100%);
    }

    .covers-static-row {
      display: inline-flex;
      align-items: flex-end;
      justify-content: center;
      gap: 22px;
      padding: 4px 0 2px;
      flex-wrap: wrap;
    }

    .cover-static-btn {
      appearance: none;
      border: none;
      background: none;
      padding: 0;
      cursor: pointer;
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 6px;
      transition: transform 200ms var(--ease);
    }

    .cover-static-btn:hover { transform: translateY(-3px); }
    .cover-static-box { width: 64px; height: 90px; }

    .cover-static-title {
      font-family: var(--serif);
      font-size: 12px;
      color: var(--ink-2);
      max-width: 104px;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }

    .carousel-shell {
      position: relative;
      max-width: 660px;
      margin: 0 auto 2px;
      padding: 0 36px;
    }

    .carousel-stage {
      position: relative;
      height: 108px;
      overflow: hidden;
      cursor: grab;
      touch-action: pan-y;
      perspective: 960px;
    }

    .carousel-stage.is-dragging { cursor: grabbing; }

    .carousel-stage::before,
    .carousel-stage::after {
      content: "";
      position: absolute;
      top: 0;
      bottom: 0;
      width: 54px;
      z-index: 25;
      pointer-events: none;
    }

    .carousel-stage::before {
      left: 0;
      background: linear-gradient(90deg, rgba(247, 249, 252, 0.96) 0%, rgba(247, 249, 252, 0) 100%);
    }

    .carousel-stage::after {
      right: 0;
      background: linear-gradient(270deg, rgba(247, 249, 252, 0.96) 0%, rgba(247, 249, 252, 0) 100%);
    }

    .carousel-card {
      position: absolute;
      left: 50%;
      top: 10px;
      width: 60px;
      height: 86px;
      margin-left: -30px;
      padding: 0;
      border: none;
      background: none;
      cursor: pointer;
      transform-origin: center center;
      will-change: transform, opacity;
    }

    .carousel-card .book-cover-frame {
      width: 100%;
      height: 100%;
      transition: box-shadow 200ms var(--ease);
    }

    .carousel-card.is-center .book-cover-frame {
      box-shadow: 0 14px 28px rgba(15, 22, 34, 0.28), 0 4px 10px rgba(15, 22, 34, 0.14);
    }

    .carousel-arrow {
      position: absolute;
      top: 38px;
      z-index: 30;
      width: 30px;
      height: 30px;
      border-radius: 50%;
      border: 1px solid var(--line-strong);
      background: rgba(255, 255, 255, 0.94);
      color: var(--ink-2);
      display: inline-flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
      box-shadow: 0 2px 6px rgba(20, 25, 32, 0.06);
      transition: border-color 150ms var(--ease), color 150ms var(--ease), opacity 150ms var(--ease);
    }

    .carousel-arrow:hover:not(:disabled) { border-color: var(--accent); color: var(--accent); }
    .carousel-arrow:disabled { opacity: 0.3; cursor: default; }
    .carousel-arrow.is-prev { left: 0; }
    .carousel-arrow.is-next { right: 0; }

    .topic-headline {
      margin: 12px auto 2px;
      max-width: 720px;
      font-family: var(--serif);
      font-size: 25px;
      font-weight: 700;
      line-height: 1.36;
      color: var(--ink);
      letter-spacing: 0.01em;
    }

    .reading-body {
      padding: 24px 52px 52px;
      display: flex;
      flex-direction: column;
      gap: 40px;
    }

    .chapter-head {
      display: flex;
      align-items: baseline;
      gap: 4px;
      padding-bottom: 10px;
      margin-bottom: 18px;
      border-bottom: 1px solid var(--line-strong);
    }

    .chapter-title {
      margin: 0;
      font-family: var(--serif);
      font-size: 21px;
      font-weight: 700;
      line-height: 1.35;
      color: var(--ink);
      letter-spacing: 0.02em;
    }

    .tree-viewport {
      position: relative;
      width: 100%;
      height: 266px;
      overflow: hidden;
      border: 1px solid var(--line);
      border-radius: 12px;
      background: var(--paper-soft);
      cursor: zoom-in;
      display: flex;
      align-items: center;
      justify-content: center;
      transition: border-color 180ms var(--ease);
    }

    .tree-viewport:hover { border-color: rgba(30, 75, 122, 0.38); }

    .tree-fit-layer {
      position: relative;
      flex-shrink: 0;
      transform-origin: center center;
    }

    .tree-links-svg {
      position: absolute;
      left: 0;
      top: 0;
      z-index: 1;
      pointer-events: none;
      overflow: visible;
      display: block;
    }

    .tree-edge {
      fill: none;
      stroke-width: 2.3;
      stroke-linecap: round;
      transition: opacity 180ms var(--ease), stroke-width 180ms var(--ease);
    }

    .tree-edge.is-dim { opacity: 0.16; }
    .tree-edge.is-hi { stroke-width: 3; }

    .tree-node {
      position: absolute;
      z-index: 2;
      background: var(--paper);
      border: 1px solid var(--line-strong);
      border-radius: 12px;
      padding: 12px 14px 11px;
      display: flex;
      flex-direction: column;
      gap: 4px;
      box-shadow: 0 2px 6px rgba(20, 25, 32, 0.05);
      transition: border-color 160ms var(--ease), opacity 180ms var(--ease), box-shadow 160ms var(--ease);
    }

    .tree-node.is-interactive { cursor: pointer; }
    .tree-node.is-interactive:hover {
      border-color: rgba(30, 75, 122, 0.48);
      box-shadow: var(--shadow-lift);
    }

    .tree-node.is-focused {
      border-color: var(--accent);
      box-shadow: 0 0 0 3px rgba(30, 75, 122, 0.14), 0 8px 20px rgba(20, 25, 32, 0.1);
    }

    .tree-node.is-dim { opacity: 0.28; }

    .tn-top {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 6px;
    }

    .tn-era { font-size: 11px; color: var(--ink-3); white-space: nowrap; }

    .rel-badge {
      display: inline-flex;
      align-items: center;
      padding: 1px 8px;
      border-radius: 999px;
      font-size: 10.5px;
      font-weight: 600;
      white-space: nowrap;
    }

    .rel-badge.is-origin { background: var(--rel-origin-soft); color: var(--rel-origin); }
    .rel-badge.is-extend { background: var(--rel-extend-soft); color: var(--rel-extend); }
    .rel-badge.is-revise { background: var(--rel-revise-soft); color: var(--rel-revise); }
    .rel-badge.is-parallel { background: var(--rel-parallel-soft); color: var(--rel-parallel); }
    .rel-badge.is-counter { background: var(--rel-counter-soft); color: var(--rel-counter); }

    .tn-title {
      margin: 0;
      font-family: var(--serif);
      font-size: 14px;
      font-weight: 700;
      color: var(--ink);
      line-height: 1.35;
    }

    .tn-author { font-size: 11.5px; color: var(--ink-3); margin-top: -1px; }

    .tn-summary {
      margin: 3px 0 0;
      font-size: 12px;
      line-height: 1.56;
      color: var(--ink-body);
    }

    .tn-status {
      margin-top: auto;
      padding-top: 4px;
      font-size: 11.5px;
      font-weight: 600;
      color: var(--accent);
      display: inline-flex;
      align-items: center;
      gap: 5px;
    }

    .tn-status.is-extended { color: var(--rel-parallel); }

    .status-dot {
      width: 6px;
      height: 6px;
      border-radius: 50%;
      background: currentColor;
      display: inline-block;
    }

    .tn-read-link {
      margin-top: auto;
      padding: 4px 0 0;
      appearance: none;
      border: none;
      background: none;
      text-align: left;
      font-size: 11.5px;
      font-weight: 600;
      color: var(--accent);
      display: inline-flex;
      align-items: center;
      gap: 5px;
      cursor: pointer;
    }

    .tn-read-link:hover { text-decoration: underline; }
    .tn-read-link.is-extended { color: var(--rel-parallel); }

    .viewport-expand-icon {
      position: absolute;
      right: 12px;
      bottom: 12px;
      z-index: 6;
      width: 30px;
      height: 30px;
      border-radius: 8px;
      border: 1px solid var(--line-strong);
      background: rgba(255, 255, 255, 0.92);
      color: var(--ink-2);
      display: inline-flex;
      align-items: center;
      justify-content: center;
      opacity: 0.72;
      pointer-events: none;
      box-shadow: 0 2px 8px rgba(20, 25, 32, 0.06);
      transition: opacity 160ms var(--ease), color 160ms var(--ease), border-color 160ms var(--ease);
    }

    .tree-viewport:hover .viewport-expand-icon {
      opacity: 1;
      color: var(--accent);
      border-color: rgba(30, 75, 122, 0.4);
    }

    .essay-blocks { display: flex; flex-direction: column; gap: 28px; }
    .essay-subblock { display: flex; flex-direction: column; gap: 11px; }
    .essay-subblock + .chapter-head,
    .essay-blocks + .chapter-head { margin-top: 36px; }
    .essay-subblock + .footnotes-drawer { margin-top: 24px; }

    .essay-subhead {
      margin: 0;
      font-family: var(--serif);
      font-size: 16.5px;
      font-weight: 600;
      line-height: 1.48;
      color: #1c2531;
      letter-spacing: 0.01em;
    }

    .reading-body .essay-p {
      margin: 0;
      font-family: var(--serif);
      font-size: 15.5px;
      line-height: 1.94;
      color: var(--ink-body);
      text-align: left;
    }

    .cite-ref {
      appearance: none;
      border: none;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      vertical-align: super;
      font-family: var(--sans);
      font-variant-numeric: tabular-nums;
      font-size: 10.5px;
      font-weight: 600;
      line-height: 1;
      min-width: 17px;
      height: 16px;
      padding: 0 4px;
      margin: 0 2px;
      border-radius: 4px;
      background: var(--accent-soft);
      color: var(--accent);
      cursor: pointer;
      transition: background 140ms var(--ease), color 140ms var(--ease), transform 140ms var(--ease);
    }

    .cite-ref:hover,
    .cite-ref.is-open { background: var(--accent); color: #ffffff; }

    .cite-popover {
      position: fixed;
      z-index: 120;
      width: min(400px, calc(100vw - 24px));
      max-height: min(300px, calc(100vh - 36px));
      overflow-y: auto;
      background: var(--paper);
      border: 1px solid var(--line-strong);
      border-radius: 12px;
      padding: 14px 16px 15px;
      box-shadow: 0 16px 40px rgba(15, 22, 34, 0.16), 0 3px 10px rgba(15, 22, 34, 0.07);
      pointer-events: auto;
    }

    .cite-popover[hidden] { display: none; }

    .cite-pop-head {
      padding-bottom: 8px;
      margin-bottom: 9px;
      border-bottom: 1px solid var(--line);
    }

    .cite-pop-source {
      display: block;
      font-size: 12px;
      font-weight: 600;
      color: var(--accent);
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }

    .cite-pop-text {
      margin: 0;
      font-family: var(--serif);
      font-size: 14px;
      line-height: 1.78;
      color: var(--ink-body);
    }

    .footnotes-drawer {
      margin-top: 6px;
      padding-top: 18px;
      border-top: 1px solid var(--line);
    }

    .footnotes-toggle {
      appearance: none;
      border: none;
      background: transparent;
      padding: 4px 0;
      display: inline-flex;
      align-items: center;
      gap: 8px;
      font-size: 13px;
      font-weight: 500;
      color: var(--ink-2);
      cursor: pointer;
      transition: color 150ms var(--ease);
    }

    .footnotes-toggle:hover { color: var(--accent); }
    .footnotes-chevron { width: 14px; height: 14px; transition: transform 180ms var(--ease); }
    .footnotes-toggle[aria-expanded="true"] .footnotes-chevron { transform: rotate(90deg); }

    .footnotes-list {
      margin: 14px 0 0;
      padding: 0;
      list-style: none;
      display: flex;
      flex-direction: column;
      gap: 12px;
    }

    .footnotes-list[hidden] { display: none; }

    .footnote-row {
      display: grid;
      grid-template-columns: 26px minmax(0, 1fr);
      gap: 10px;
      align-items: baseline;
      padding-bottom: 12px;
      border-bottom: 1px solid var(--line);
    }

    .footnote-row:last-child { padding-bottom: 0; border-bottom: none; }
    .footnote-num { font-size: 12px; font-weight: 600; color: var(--accent); }

    .footnote-quote {
      margin: 0;
      font-family: var(--serif);
      font-size: 14px;
      line-height: 1.78;
      color: var(--ink-body);
    }

    .footnote-meta { margin-top: 4px; font-size: 12px; color: var(--ink-3); }

    /* 全图查看灯箱 */
    .lightbox-backdrop {
      position: fixed;
      inset: 0;
      z-index: 100;
      background: rgba(16, 21, 29, 0.5);
      backdrop-filter: blur(8px);
      -webkit-backdrop-filter: blur(8px);
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 24px;
    }

    .lightbox-backdrop[hidden] { display: none; }

    .lightbox-dialog {
      width: min(1240px, 94vw);
      height: min(820px, 88vh);
      background: var(--paper);
      border: 1px solid var(--line-strong);
      border-radius: 16px;
      box-shadow: 0 28px 72px rgba(10, 15, 24, 0.28);
      display: flex;
      flex-direction: column;
      overflow: hidden;
    }

    .lightbox-header {
      padding: 14px 22px;
      border-bottom: 1px solid var(--line);
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
      flex-wrap: wrap;
    }

    .lightbox-title-group { display: flex; align-items: baseline; gap: 12px; }

    .lightbox-title {
      margin: 0;
      font-family: var(--serif);
      font-size: 17.5px;
      font-weight: 700;
      color: var(--ink);
    }

    .lightbox-controls { display: inline-flex; align-items: center; gap: 6px; }

    .lb-btn {
      appearance: none;
      border: 1px solid var(--line-strong);
      background: var(--paper);
      color: var(--ink-2);
      border-radius: 8px;
      height: 30px;
      padding: 0 10px;
      font-size: 12.5px;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      transition: border-color 150ms var(--ease), color 150ms var(--ease);
    }

    .lb-btn:hover { border-color: var(--accent); color: var(--accent); }

    .lightbox-canvas {
      position: relative;
      flex: 1;
      overflow: hidden;
      cursor: grab;
      background: var(--paper-soft);
    }

    .lightbox-canvas.is-panning { cursor: grabbing; }

    .lightbox-world {
      position: absolute;
      left: 0;
      top: 0;
      transform-origin: 0 0;
    }

    .lightbox-footer {
      padding: 10px 22px;
      border-top: 1px solid var(--line);
      background: var(--paper);
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 14px;
      flex-wrap: wrap;
      font-size: 12px;
      color: var(--ink-2);
    }

    .lb-legend { display: inline-flex; align-items: center; gap: 14px; flex-wrap: wrap; }
    .lb-legend-item { display: inline-flex; align-items: center; gap: 6px; white-space: nowrap; }
    .lb-line { width: 15px; height: 0; border-top: 2px solid var(--rel-extend); display: inline-block; }
    .lb-line.is-revise { border-top-color: var(--rel-revise); }
    .lb-line.is-parallel { border-top-color: var(--rel-parallel); }
    .lb-line.is-counter { border-top: 2px dashed var(--rel-counter); }

    /* 思辨书单（方案 A） */
    .subview-narrow { max-width: 1020px; margin: 0 auto; }

    .page-head-row {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
      flex-wrap: wrap;
      margin-bottom: 12px;
    }

    .page-title-group { display: inline-flex; align-items: baseline; gap: 10px; }

    .subview-lead {
      margin: 0 0 22px;
      font-size: 14px;
      color: var(--ink-2);
      line-height: 1.75;
    }

    .counter-stack { display: flex; flex-direction: column; gap: 20px; }

    .counter-card {
      position: relative;
      display: grid;
      grid-template-columns: 186px minmax(0, 1fr);
      border-radius: 16px;
      border: 1px solid rgba(var(--c-deep), 0.16);
      background: var(--paper);
      overflow: hidden;
      box-shadow: var(--shadow-sheet);
      transition: transform 220ms var(--ease), box-shadow 220ms var(--ease);
    }

    .counter-card:hover { transform: translateY(-2px); box-shadow: var(--shadow-lift); }

    .counter-bg {
      position: absolute;
      inset: -24px;
      background-size: cover;
      background-position: 16% 45%;
      filter: blur(28px) saturate(1.32);
      opacity: 0.24;
      pointer-events: none;
    }

    .counter-veil {
      position: absolute;
      inset: 0;
      pointer-events: none;
      background: linear-gradient(
        102deg,
        rgba(var(--c-tint), 0.86) 0%,
        rgba(var(--c-tint), 0.56) 24%,
        rgba(255, 255, 255, 0.92) 44%,
        rgba(255, 255, 255, 0.97) 100%
      );
    }

    .counter-left {
      position: relative;
      z-index: 2;
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 26px 20px;
    }

    .counter-cover { width: 110px; height: 158px; }

    .counter-right {
      position: relative;
      z-index: 2;
      padding: 24px 34px 22px 12px;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      gap: 14px;
      min-width: 0;
    }

    .counter-top-row {
      display: flex;
      align-items: flex-start;
      justify-content: space-between;
      gap: 16px;
      flex-wrap: wrap;
    }

    .counter-clean-title {
      margin: 0;
      font-family: var(--serif);
      font-size: 22px;
      font-weight: 700;
      line-height: 1.3;
      color: var(--ink);
    }

    .counter-en-title {
      margin-top: 3px;
      font-family: var(--en-serif);
      font-style: italic;
      font-size: 13.5px;
      color: var(--ink-2);
    }

    .counter-sub-zh {
      margin-top: 3px;
      font-family: var(--serif);
      font-size: 13.5px;
      color: var(--ink-2);
    }

    .counter-meta-line { margin-top: 4px; font-size: 12.5px; color: var(--ink-3); }

    .against-pill {
      display: inline-flex;
      align-items: center;
      padding: 4px 12px;
      border-radius: 999px;
      background: rgba(var(--c-deep), 0.08);
      border: 1px solid rgba(var(--c-deep), 0.18);
      color: rgb(var(--c-deep));
      font-size: 12px;
      font-weight: 600;
      white-space: nowrap;
    }

    .counter-contrast-prose {
      margin: 0;
      padding-top: 14px;
      border-top: 1px solid var(--line);
      font-family: var(--serif);
      font-size: 15.5px;
      line-height: 1.88;
      color: var(--ink-body);
    }

    .counter-foot-actions {
      padding-top: 12px;
      border-top: 1px solid var(--line);
      display: flex;
      align-items: center;
      gap: 10px;
      flex-wrap: wrap;
    }

    .platform-btn {
      display: inline-flex;
      align-items: center;
      gap: 7px;
      padding: 6px 12px 6px 8px;
      border-radius: 999px;
      border: 1px solid var(--line-strong);
      background: rgba(255, 255, 255, 0.88);
      font-size: 12.5px;
      font-weight: 500;
      color: var(--ink);
      transition: background 160ms var(--ease), border-color 160ms var(--ease), transform 160ms var(--ease), box-shadow 160ms var(--ease);
    }

    .platform-btn:hover { transform: translateY(-1px); box-shadow: 0 4px 12px rgba(20, 25, 32, 0.08); }
    .platform-btn.is-douban:hover { background: #eef8f1; border-color: rgba(0, 119, 34, 0.34); color: #0b6623; }
    .platform-btn.is-weread:hover { background: #eef6ff; border-color: rgba(27, 136, 238, 0.34); color: #1268be; }

    .platform-btn.is-compact { padding: 5px 11px 5px 7px; font-size: 12px; gap: 6px; }
    .platform-btn.is-compact .platform-icon-img { width: 17px; height: 17px; border-radius: 4px; }

    .platform-icon-img {
      width: 20px;
      height: 20px;
      border-radius: 5px;
      object-fit: cover;
      display: block;
      flex-shrink: 0;
      box-shadow: 0 1px 2px rgba(15, 20, 30, 0.14);
    }

    .platform-chevron {
      width: 12px;
      height: 12px;
      opacity: 0.45;
      transition: transform 160ms var(--ease), opacity 160ms var(--ease);
    }

    .platform-btn:hover .platform-chevron { opacity: 0.85; transform: translateX(2px); }

    .empty-card {
      background: var(--paper);
      border: 1px solid var(--line);
      border-radius: 16px;
      padding: 64px 28px;
      text-align: center;
      box-shadow: var(--shadow-card);
      max-width: 920px;
      margin: 0 auto;
    }

    .empty-card h2 {
      margin: 0 0 10px;
      font-family: var(--serif);
      font-size: 21px;
      font-weight: 600;
    }

    .empty-card p {
      margin: 0;
      font-family: var(--serif);
      font-size: 14.5px;
      color: var(--ink-2);
    }

    @media (max-width: 960px) {
      .topbar-inner { padding: 0 20px; grid-template-columns: auto 1fr auto; gap: 12px; }
      .nav { justify-content: center; gap: 20px; }
      .stage { padding: 22px 20px 68px; }
      .thematic-layout { grid-template-columns: minmax(0, 1fr); }
      .topic-sidebar { display: none; }
      .reading-rail-bar { display: flex; }
      .topic-hero { padding: 18px 24px 16px; }
      .reading-body { padding: 20px 26px 40px; }
      .book-masthead, .sheet-body {
        padding-left: 28px;
        padding-right: 28px;
      }
      .filter-row { grid-template-columns: 44px minmax(0, 1fr); }
      .filter-row-right { grid-column: 1 / -1; margin-left: 54px; }
      .counter-card { grid-template-columns: 1fr; }
      .counter-right { padding: 20px 22px 22px; }
    }

    @media (max-width: 640px) {
      .topbar-inner { padding: 0 16px; height: 56px; grid-template-columns: auto 1fr; gap: 8px; }
      .topbar-meta { display: none; }
      .brand-title { font-size: 17px; }
      .nav { justify-content: flex-end; gap: 16px; }
      .nav-tab { height: 56px; font-size: 14.5px; }
      .stage { padding: 18px 14px 56px; }
      .page-title { font-size: 24px; }
      .filter-row { grid-template-columns: 1fr; gap: 6px; }
      .month-substrip, .filter-row-right { margin-left: 0; }
      .ribbon-card {
        grid-template-columns: minmax(0, 1fr) 76px;
        gap: 14px;
        padding: 16px;
        border-radius: 15px;
      }
      .ribbon-list.is-stacked .ribbon-card { min-height: 158px; padding: 14px 16px 16px; }
      .ribbon-eyebrow { font-size: 11.5px; margin-bottom: 4px; }
      .ribbon-title-row { gap: 4px 10px; margin-bottom: 4px; }
      .ribbon-list.is-stacked .ribbon-title { font-size: 18px; line-height: 1.26; }
      .ribbon-title { font-size: 19px; }
      .ribbon-author { font-size: 12.5px; }
      .ribbon-liner { font-size: 13.5px; line-height: 1.72; }
      .ribbon-list.is-stacked .ribbon-liner { display: none; }
      .ribbon-cover { width: 72px; height: 104px; }
      .topic-hero { padding: 16px 14px 14px; }
      .carousel-shell { padding: 0 32px; }
      .topic-headline { font-size: 20px; }
      .chapter-title { font-size: 19px; }
      .reading-body { padding: 18px 16px 36px; gap: 30px; }
      .essay-subblock + .chapter-head,
      .essay-blocks + .chapter-head { margin-top: 28px; }
      .tree-viewport { height: 224px; }
      .counter-left { padding: 22px 16px; }
      .counter-right { padding: 18px 18px 20px; }
      .against-pill { white-space: normal; }
      .lightbox-backdrop { padding: 12px; }
      .lightbox-dialog { width: 100%; height: 90vh; }
      .lightbox-header { padding: 12px 14px; }
      .book-masthead {
        grid-template-columns: 88px minmax(0, 1fr);
        gap: 18px;
        padding: 24px 18px;
      }
      .masthead-cover { width: 88px; height: 128px; }
      .masthead-title { font-size: 24px; }
      .sheet-body { padding-left: 18px; padding-right: 18px; }
    }
  </style>
</head>
<body>
  <header class="topbar">
    <div class="topbar-inner">
      <div class="brand-group">
        <button type="button" class="brand" id="brandHome" aria-label="返回书架首页">
          <svg width="26" height="26" viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
            <path d="M22.2 20.5H36.2L42.8 34.4H15.2L22.2 20.5Z" fill="var(--m-glow)" opacity="0.22" />
            <path d="M8.0 39.8H17.6C17.6 36.8 15.5 34.8 12.8 34.8C10.1 34.8 8.0 36.8 8.0 39.8Z" fill="var(--m-ink)" />
            <path d="M12.8 35.4C11.4 21.4 14.4 10.2 24.4 10.2C27.8 10.2 29.5 11.7 29.8 14.0" stroke="var(--m-ink)" stroke-width="3.2" stroke-linecap="round" fill="none" />
            <circle cx="29.4" cy="21.5" r="3.4" fill="var(--m-glow)" />
            <path d="M21.2 20.8C21.2 15.5 24.8 12.4 29.5 12.4C34.2 12.4 37.8 15.5 37.8 20.8C37.8 21.5 37.2 22.1 36.4 22.1H22.6C21.8 22.1 21.2 21.5 21.2 20.8Z" fill="var(--m-shade)" />
            <path d="M19.2 34.0C23.0 31.8 27.1 32.2 30.2 34.6C33.3 32.2 37.4 31.8 41.2 34.0V39.4C37.4 37.5 33.3 37.9 30.2 40.2C27.1 37.9 23.0 37.5 19.2 39.4V34.0Z" fill="var(--m-page)" stroke="var(--m-ink)" stroke-width="2.15" stroke-linejoin="round" />
            <line x1="30.2" y1="34.6" x2="30.2" y2="39.8" stroke="var(--m-ink)" stroke-width="1.8" stroke-linecap="round" />
          </svg>
          <span class="brand-title">书斋</span>
          <span class="brand-divider" aria-hidden="true">·</span>
          <span class="brand-wordmark">Commonplace</span>
        </button>
      </div>

      <nav class="nav" aria-label="主导航">
        <button type="button" class="nav-tab active" data-tab="shelf">书架</button>
        <button type="button" class="nav-tab" data-tab="comparisons">主题阅读</button>
        <button type="button" class="nav-tab" data-tab="extended">思辨书单</button>
      </nav>

      <div class="topbar-meta tabular">
        <span class="source-pill">
          <span class="sync-dot" aria-hidden="true"></span>
          <span class="source-trigger-label" id="sourcePillText"></span>
        </span>
      </div>
    </div>
  </header>

  <main class="stage" id="app"></main>

  <div class="cite-popover" id="citePopover" role="tooltip" hidden>
    <div class="cite-pop-head">
      <span class="cite-pop-source" id="citePopSource"></span>
    </div>
    <p class="cite-pop-text" id="citePopText"></p>
  </div>

  <div class="drawer-backdrop" id="drawerBackdrop" hidden>
    <div class="drawer-panel" role="dialog" aria-modal="true" aria-label="主题目录">
      <div class="sidebar-head">
        <div class="sidebar-title-wrap">
          <h2 class="sidebar-title">主题目录</h2>
        </div>
        <button type="button" class="rail-toggle-btn" id="closeDrawerBtn" aria-label="关闭目录">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
            <path d="M18 6L6 18M6 6l12 12" stroke-linecap="round" />
          </svg>
        </button>
      </div>
      <div class="sidebar-search-wrap">
        <svg class="sidebar-search-icon" width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
          <circle cx="11" cy="11" r="7" />
          <path d="M20 20l-3.5-3.5" stroke-linecap="round" />
        </svg>
        <input type="search" class="sidebar-search" id="drawerTopicSearch" placeholder="搜索主题" autocomplete="off" />
      </div>
      <div class="sidebar-list" id="drawerTopicList"></div>
    </div>
  </div>

  <div class="lightbox-backdrop" id="lightboxBackdrop" hidden>
    <div class="lightbox-dialog" role="dialog" aria-modal="true" aria-label="完整思想脉络图">
      <div class="lightbox-header">
        <div class="lightbox-title-group">
          <h3 class="lightbox-title">思想脉络</h3>
        </div>
        <div class="lightbox-controls">
          <button type="button" class="lb-btn" id="lbZoomOut" aria-label="缩小">−</button>
          <button type="button" class="lb-btn tabular" id="lbZoomReset" aria-label="重置视图">100%</button>
          <button type="button" class="lb-btn" id="lbZoomIn" aria-label="放大">+</button>
          <button type="button" class="lb-btn" id="lbClose">关闭</button>
        </div>
      </div>
      <div class="lightbox-canvas" id="lightboxCanvas">
        <div class="lightbox-world" id="lightboxWorld"></div>
      </div>
      <div class="lightbox-footer" id="lightboxFooter"></div>
    </div>
  </div>

  <script>
    const DATA = __DATA_JSON__;
    const ICONS = __ICONS_JSON__;

    const state = {
      tab: "shelf",
      bookId: null,
      bookSubTab: "essay",
      comparisonId: (DATA.comparisons && DATA.comparisons[0] && DATA.comparisons[0].id) || "",
      filterYear: "all",
      filterMonth: "all",
      filterTheme: "all",
      shelfModePref: "stack",
      railCollapsed: false,
      topicSearch: "",
      expandedGroups: new Set(),
      footnotesOpen: false,
      lbFocusedId: null
    };

    const appEl = document.getElementById("app");
    const bookMap = new Map((DATA.books || []).map((b) => [b.id, b]));
    document.getElementById("sourcePillText").textContent =
      `${DATA.source_label || "本地笔记"} · ${(DATA.books || []).length} 册`;

    function esc(str) {
      return String(str || "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");
    }

    function safeImgUrl(url) {
      const s = String(url || "").trim();
      if (/^data:image\\/(?:png|jpeg|webp|gif|svg\\+xml);base64,[A-Za-z0-9+/=]+$/i.test(s)) {
        return s;
      }
      return "";
    }

    function safeHttpUrl(url) {
      const s = String(url || "").trim();
      if (/^https?:\\/\\/[^\\s"'<>]+$/i.test(s)) return s;
      return "";
    }

    function safeCssRgb(val, fallback) {
      const m = /^\\s*(\\d{1,3})\\s*,\\s*(\\d{1,3})\\s*,\\s*(\\d{1,3})\\s*$/.exec(String(val || ""));
      if (!m) return fallback;
      const clamp = (n) => Math.max(0, Math.min(255, Number(n)));
      return `${clamp(m[1])}, ${clamp(m[2])}, ${clamp(m[3])}`;
    }

    function safeCssHex(val, fallback) {
      const s = String(val || "").trim();
      return /^#[0-9a-fA-F]{3,8}$/.test(s) ? s : fallback;
    }

    function renderInlineResearchMd(raw) {
      const text = String(raw || "");
      const tokenRe = /`([^`]+)`|\\*\\*([^*]+)\\*\\*|\\*([^*]+)\\*|\\[([^\\]]+)\\]\\(([^)]+)\\)/g;
      let out = "";
      let lastIdx = 0;
      let m;
      while ((m = tokenRe.exec(text)) !== null) {
        if (m.index > lastIdx) out += esc(text.slice(lastIdx, m.index));
        if (m[1] !== undefined) {
          out += `<code class="research-code">${esc(m[1])}</code>`;
        } else if (m[2] !== undefined) {
          out += `<strong>${esc(m[2])}</strong>`;
        } else if (m[3] !== undefined) {
          out += `<em>${esc(m[3])}</em>`;
        } else if (m[4] !== undefined) {
          const href = safeHttpUrl(m[5]);
          if (href) {
            out += `<a class="research-link" href="${esc(href)}" target="_blank" rel="noopener noreferrer">${esc(m[4])}</a>`;
          } else {
            out += esc(m[4]);
          }
        }
        lastIdx = m.index + m[0].length;
      }
      if (lastIdx < text.length) out += esc(text.slice(lastIdx));
      return out;
    }

    function renderResearchMarkdown(raw) {
      const src = String(raw || "").replace(/\\r\\n?/g, "\\n").trim();
      if (!src) return "";
      const lines = src.split("\\n");
      const out = [];
      let i = 0;
      while (i < lines.length) {
        const trimmed = lines[i].trim();
        if (!trimmed) {
          i += 1;
          continue;
        }
        if (/^(?:-{3,}|\\*{3,}|_{3,})$/.test(trimmed)) {
          out.push('<hr class="research-hr" />');
          i += 1;
          continue;
        }
        const hMatch = /^(#{1,4})\\s+(.+)$/.exec(trimmed);
        if (hMatch) {
          const level = hMatch[1].length;
          const tag = level <= 3 ? "h3" : "h4";
          const cls = level <= 3 ? "research-h3" : "research-h4";
          out.push(`<${tag} class="${cls}">${renderInlineResearchMd(hMatch[2].trim())}</${tag}>`);
          i += 1;
          continue;
        }
        if (trimmed.startsWith(">")) {
          const qLines = [];
          while (i < lines.length && lines[i].trim().startsWith(">")) {
            let content = lines[i].trim().replace(/^>+\\s?/, "").trim();
            const callout = /^\\[!([A-Za-z0-9_-]+)\\][-+]?\\s*(.*)$/.exec(content);
            if (callout) {
              content = callout[2].trim();
            }
            if (content) qLines.push(content);
            i += 1;
          }
          if (qLines.length) {
            out.push(`<blockquote class="research-quote">${qLines.map((l) => `<p>${renderInlineResearchMd(l)}</p>`).join("")}</blockquote>`);
          }
          continue;
        }
        if (/^[-*+]\\s+/.test(trimmed)) {
          const items = [];
          while (i < lines.length && /^[-*+]\\s+/.test(lines[i].trim())) {
            items.push(lines[i].trim().replace(/^[-*+]\\s+/, "").trim());
            i += 1;
          }
          out.push(`<ul class="research-list">${items.map((it) => `<li>${renderInlineResearchMd(it)}</li>`).join("")}</ul>`);
          continue;
        }
        if (/^\\d+[\\.、)]\\s+/.test(trimmed)) {
          const items = [];
          while (i < lines.length && /^\\d+[\\.、)]\\s+/.test(lines[i].trim())) {
            items.push(lines[i].trim().replace(/^\\d+[\\.、)]\\s+/, "").trim());
            i += 1;
          }
          out.push(`<ol class="research-list">${items.map((it) => `<li>${renderInlineResearchMd(it)}</li>`).join("")}</ol>`);
          continue;
        }
        const pLines = [];
        while (i < lines.length) {
          const t = lines[i].trim();
          if (
            !t ||
            /^(#{1,4})\\s+/.test(t) ||
            t.startsWith(">") ||
            /^[-*+]\\s+/.test(t) ||
            /^\\d+[\\.、)]\\s+/.test(t) ||
            /^(?:-{3,}|\\*{3,}|_{3,})$/.test(t)
          ) {
            break;
          }
          pLines.push(t);
          i += 1;
        }
        if (pLines.length) {
          out.push(`<p class="essay-p">${renderInlineResearchMd(pLines.join(" "))}</p>`);
        }
      }
      return out.join("");
    }

    function stripBookMarks(raw) {
      return String(raw || "").replace(/^[《〈]+|[》〉]+$/g, "").trim();
    }

    function formatCiteSource(book, chapter) {
      const cleanBook = stripBookMarks(book);
      const titlePart = cleanBook ? `《${cleanBook}》` : "";
      const chPart = String(chapter || "").trim();
      if (titlePart && chPart) return `${titlePart} · ${chPart}`;
      return titlePart || chPart || "原文摘录";
    }

    function parseCounterSubtitle(raw) {
      const cleaned = String(raw || "").replace(/^原名[\\s：:]+/, "").trim();
      if (!cleaned) return null;
      const latinChars = (cleaned.match(/[A-Za-z]/g) || []).length;
      const cjkChars = (cleaned.match(/[\\u4e00-\\u9fff]/g) || []).length;
      return { text: cleaned, isLatin: latinChars > cjkChars };
    }

    function resolveContrastProse(item) {
      const direct = String(item.contrast_prose || "").trim();
      if (direct) return direct;
      const c = String(item.challenges || "").trim();
      const r = String(item.reason || "").trim();
      if (c && r) {
        const cNorm = c.replace(/[。；;\\s]+$/, "") + "。";
        return r.startsWith(c.slice(0, 16)) ? r : `${cNorm}${r}`;
      }
      return r || c;
    }

    function resolveTopicCategory(comp) {
      const cat = String((comp && comp.category) || "").trim();
      if (cat) return cat;
      if (comp && Array.isArray(comp.themes) && comp.themes.length && comp.themes[0]) return comp.themes[0];
      return "专题阅读";
    }

    function normalizeCitations(citations) {
      const list = [];
      const map = new Map();
      (citations || []).forEach((ci, idx) => {
        const id = typeof ci.id === "number" && ci.id > 0 ? ci.id : idx + 1;
        const item = {
          id,
          book: String(ci.book || "").trim(),
          chapter: String(ci.chapter || "").trim(),
          text: String(ci.text || "").trim()
        };
        list.push(item);
        map.set(id, item);
      });
      return { list, map };
    }

    function resolveCoreClaims(comp) {
      if (Array.isArray(comp.core_claims) && comp.core_claims.length) return comp.core_claims;
      return (comp.positions || []).map((pos) => ({
        title: pos.stance && pos.stance !== pos.prose ? pos.stance : stripBookMarks(pos.label),
        body: pos.prose || pos.stance || "",
        cite_ids: []
      }));
    }

    if (DATA.comparisons && DATA.comparisons[0]) {
      state.expandedGroups.add(resolveTopicCategory(DATA.comparisons[0]));
    }

    const PLATFORM_CHEVRON_SVG = `<svg class="platform-chevron" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" aria-hidden="true"><path d="M9 6l6 6-6 6" stroke-linecap="round" stroke-linejoin="round"/></svg>`;

    function extractBookYear(book) {
      if (book.year && /^\\d{4}$/.test(book.year)) return book.year;
      const m = String(book.year_month || book.read_date || "").match(/(19|20)\\d{2}/);
      return m ? m[0] : "";
    }

    function extractBookMonth(book) {
      const ym = String(book.year_month || "");
      const m1 = ym.match(/^\\d{4}-(\\d{2})$/);
      if (m1) return m1[1];
      const m2 = String(book.read_date || "").match(/(\\d{1,2})\\s*月/);
      if (m2) return m2[1].padStart(2, "0");
      return "";
    }

    /* ==============================================================
       确定性横向分支树状思想脉络布局引擎
       ============================================================== */
    const REL_META = {
      origin: { label: "理论源头", color: "#525d6d" },
      extend: { label: "延续发展", color: "#1e4b7a" },
      revise: { label: "修正转向", color: "#945b1e" },
      parallel: { label: "并行路线", color: "#1d6952" },
      counter: { label: "反方观点", color: "#983636" }
    };

    function normalizeTitleKey(raw) {
      return String(raw || "")
        .replace(/[《》〈〉「」『』\\s]/g, "")
        .toLowerCase();
    }

    function resolveRelationKey(node, idx) {
      const raw = String(node.relation || node.stage || "").trim();
      if (raw.includes("反方") || raw.includes("反制") || raw.includes("质疑")) {
        return { key: "counter", label: "反方观点" };
      }
      if (raw.includes("并行") || raw.includes("竞争") || raw.includes("分叉")) {
        return { key: "parallel", label: "并行路线" };
      }
      if (raw.includes("修正") || raw.includes("转向")) {
        return { key: "revise", label: "修正转向" };
      }
      if (raw.includes("延续") || raw.includes("继承")) {
        return { key: "extend", label: "延续发展" };
      }
      if (idx === 0 || raw.includes("源头") || raw.includes("起点")) {
        return { key: "origin", label: "理论源头" };
      }
      return { key: "extend", label: raw || "延续发展" };
    }

    function computeLineageTreeLayout(nodes) {
      const items = nodes.map((raw, idx) => {
        const rel = resolveRelationKey(raw, idx);
        return {
          id: `ln_${idx}`,
          parentId: null,
          relKey: rel.key,
          relLabel: rel.label,
          raw
        };
      });

      const titleKeys = items.map((it) => normalizeTitleKey(it.raw.title));

      items.forEach((it, idx) => {
        if (idx === 0) return;
        const pRaw = String(it.raw.parent || "").trim();
        if (pRaw) {
          const pKey = normalizeTitleKey(pRaw);
          let foundIdx = titleKeys.findIndex((tk, j) => j !== idx && tk === pKey);
          if (foundIdx < 0) {
            foundIdx = titleKeys.findIndex(
              (tk, j) => j !== idx && tk && pKey && (tk.includes(pKey) || pKey.includes(tk))
            );
          }
          if (foundIdx >= 0) {
            it.parentId = items[foundIdx].id;
            return;
          }
        }
        it.parentId = items[idx - 1].id;
      });

      const byId = Object.fromEntries(items.map((it) => [it.id, it]));
      items.forEach((it) => {
        const seen = new Set([it.id]);
        let cur = it.parentId;
        while (cur && byId[cur]) {
          if (seen.has(cur)) {
            it.parentId = null;
            break;
          }
          seen.add(cur);
          cur = byId[cur].parentId;
        }
      });

      const childrenMap = {};
      items.forEach((it) => { childrenMap[it.id] = []; });
      const roots = [];
      items.forEach((it) => {
        if (it.parentId && byId[it.parentId]) {
          childrenMap[it.parentId].push(it);
        } else {
          roots.push(it);
        }
      });

      let maxDepth = 0;
      function measureDepth(it, d) {
        if (d > maxDepth) maxDepth = d;
        (childrenMap[it.id] || []).forEach((k) => measureDepth(k, d + 1));
      }
      roots.forEach((r) => measureDepth(r, 0));

      const colCount = Math.max(1, maxDepth + 1);
      const NODE_W = 240;
      const titleCharsPerLine = Math.max(10, Math.floor((NODE_W - 28) / 14.5));
      const summaryCharsPerLine = Math.max(12, Math.floor((NODE_W - 28) / 12.2));
      const NODE_H = Math.max(
        182,
        ...items.map((it) => {
          const titleLen = String(it.raw.title || "").length;
          const summaryLen = String(it.raw.summary || "").length;
          const titleLines = Math.max(1, Math.ceil(titleLen / titleCharsPerLine));
          const summaryLines = summaryLen > 0 ? Math.ceil(summaryLen / summaryCharsPerLine) : 0;
          const hasAuthor = Boolean(it.raw.author);
          const hasLink = (it.raw.kind === "read" && Boolean(it.raw.book_id)) || it.raw.kind === "extended";
          return 24 + 22 + 18 + titleLines * 20 + (hasAuthor ? 18 : 0) + summaryLines * 19.5 + (hasLink ? 24 : 0) + 12;
        })
      );
      const COL_GAP = 54;
      const ROW_GAP = 22;
      const PAD_X = 18;
      const PAD_Y = 18;

      const positions = {};
      let leafIdx = 0;

      function place(it, depth) {
        const kids = childrenMap[it.id] || [];
        const x = PAD_X + depth * (NODE_W + COL_GAP);
        if (!kids.length) {
          const y = PAD_Y + leafIdx * (NODE_H + ROW_GAP);
          leafIdx += 1;
          positions[it.id] = { x, y, w: NODE_W, h: NODE_H };
          return y;
        }
        const ys = kids.map((k) => place(k, depth + 1));
        const y = (ys[0] + ys[ys.length - 1]) / 2;
        positions[it.id] = { x, y, w: NODE_W, h: NODE_H };
        return y;
      }
      roots.forEach((r) => place(r, 0));

      const edges = [];
      items.forEach((it) => {
        if (it.parentId && positions[it.parentId] && positions[it.id]) {
          const p = positions[it.parentId];
          const c = positions[it.id];
          const x1 = p.x + p.w;
          const y1 = p.y + p.h / 2;
          const x2 = c.x - 2;
          const y2 = c.y + c.h / 2;
          const midX = x1 + (x2 - x1) * 0.52;
          edges.push({
            from: it.parentId,
            to: it.id,
            relKey: it.relKey,
            color: REL_META[it.relKey].color,
            d: `M ${x1} ${y1} C ${midX} ${y1}, ${midX} ${y2}, ${x2} ${y2}`
          });
        }
      });

      const width = PAD_X * 2 + colCount * NODE_W + maxDepth * COL_GAP;
      const height = PAD_Y * 2 + Math.max(1, leafIdx) * NODE_H + Math.max(0, leafIdx - 1) * ROW_GAP;
      return { items, positions, edges, width, height };
    }

    function getBranchNodeSet(items, focusId) {
      if (!focusId) return null;
      const byId = Object.fromEntries(items.map((it) => [it.id, it]));
      if (!byId[focusId]) return null;
      const set = new Set([focusId]);
      let cur = byId[focusId];
      while (cur && cur.parentId && byId[cur.parentId]) {
        set.add(cur.parentId);
        cur = byId[cur.parentId];
      }
      const q = [focusId];
      while (q.length) {
        const id = q.shift();
        items.forEach((it) => {
          if (it.parentId === id && !set.has(it.id)) {
            set.add(it.id);
            q.push(it.id);
          }
        });
      }
      return set;
    }

    /* ==============================================================
       GPU 弹簧物理堆叠引擎
       ============================================================== */
    const stackEng = {
      rafId: null,
      ro: null,
      active: false,
      listEl: null,
      cards: [],
      states: [],
      activeIdx: -1,
      pointerY: -1,
      cardH: 204,
      peek: 94,
      openGap: 18,
      openShift: 128,
      lastTs: 0
    };

    function applyCardTransform(el, st, zIndex, isActive) {
      const nextTransform = `translate3d(0, ${st.y.toFixed(1)}px, 0) rotateX(${st.rotX.toFixed(2)}deg) rotateZ(${st.rotZ.toFixed(2)}deg) scale(${st.scale.toFixed(4)})`;
      if (el.dataset.tf !== nextTransform) {
        el.dataset.tf = nextTransform;
        el.style.transform = nextTransform;
      }
      const nextZ = String(zIndex);
      if (el.style.zIndex !== nextZ) {
        el.style.zIndex = nextZ;
      }
      el.classList.toggle("is-active-card", isActive);
    }

    function stopStackEngine() {
      if (stackEng.rafId !== null) {
        cancelAnimationFrame(stackEng.rafId);
        stackEng.rafId = null;
      }
      if (stackEng.listEl) {
        stackEng.listEl.classList.remove("is-animating");
      }
      if (stackEng.ro) {
        stackEng.ro.disconnect();
        stackEng.ro = null;
      }
      stackEng.active = false;
      stackEng.listEl = null;
      stackEng.cards = [];
      stackEng.states = [];
      stackEng.activeIdx = -1;
      stackEng.pointerY = -1;
      stackEng.lastTs = 0;
    }

    function kickStackSpring() {
      if (!stackEng.active || stackEng.rafId !== null) return;
      stackEng.lastTs = 0;
      if (stackEng.listEl) stackEng.listEl.classList.add("is-animating");

      function tick(ts) {
        if (!stackEng.active) return;
        const rawDt = stackEng.lastTs ? Math.min((ts - stackEng.lastTs) / 1000, 0.05) : 0.016;
        stackEng.lastTs = ts;

        const { states, activeIdx, pointerY, cardH, peek, openShift } = stackEng;
        for (let i = 0; i < states.length; i++) {
          const st = states[i];
          const altZ = i % 2 === 0 ? -0.62 : 0.56;
          if (activeIdx === -1) {
            st.ty = i * peek;
            st.tRotX = 2.1;
            st.tRotZ = altZ;
            st.tScale = 1.0;
          } else if (i < activeIdx) {
            const dist = activeIdx - i;
            st.ty = i * peek - Math.max(0, 7 - dist * 3);
            st.tRotX = 2.6;
            st.tRotZ = altZ;
            st.tScale = 0.992;
          } else if (i === activeIdx) {
            let microY = 0;
            let microPitch = 0;
            if (pointerY >= 0) {
              const cardTop = i * peek;
              const ratio = Math.max(-1, Math.min(1, ((pointerY - cardTop) / Math.max(1, cardH)) * 2 - 1));
              microY = ratio * 3.0;
              microPitch = -ratio * 0.7;
            }
            st.ty = i * peek - 4 + microY;
            st.tRotX = microPitch;
            st.tRotZ = 0;
            st.tScale = 1.012;
          } else {
            st.ty = i * peek + openShift;
            st.tRotX = 2.3;
            st.tRotZ = altZ;
            st.tScale = 0.996;
          }
        }

        const stiffness = 340;
        const damping = 34;
        const subSteps = rawDt > 0.02 ? 2 : 1;
        const stepDt = rawDt / subSteps;
        const lerp = 1 - Math.exp(-rawDt * 18);
        let moving = false;

        for (let i = 0; i < stackEng.cards.length; i++) {
          const st = states[i];
          for (let s = 0; s < subSteps; s++) {
            const ay = (st.ty - st.y) * stiffness - st.vy * damping;
            st.vy += ay * stepDt;
            st.y += st.vy * stepDt;
          }
          st.rotX += (st.tRotX - st.rotX) * lerp;
          st.rotZ += (st.tRotZ - st.rotZ) * lerp;
          st.scale += (st.tScale - st.scale) * lerp;

          if (
            Math.abs(st.ty - st.y) > 0.08 ||
            Math.abs(st.vy) > 0.12 ||
            Math.abs(st.tRotX - st.rotX) > 0.03 ||
            Math.abs(st.tRotZ - st.rotZ) > 0.02 ||
            Math.abs(st.tScale - st.scale) > 0.0005
          ) {
            moving = true;
          } else {
            st.y = st.ty;
            st.vy = 0;
            st.rotX = st.tRotX;
            st.rotZ = st.tRotZ;
            st.scale = st.tScale;
          }
          const isAct = i === stackEng.activeIdx;
          applyCardTransform(stackEng.cards[i], st, isAct ? 40 : i + 1, isAct);
        }

        if (moving) {
          stackEng.rafId = requestAnimationFrame(tick);
        } else {
          stackEng.rafId = null;
          stackEng.lastTs = 0;
          if (stackEng.listEl) stackEng.listEl.classList.remove("is-animating");
        }
      }

      stackEng.rafId = requestAnimationFrame(tick);
    }

    function initStackEngine(listEl) {
      stopStackEngine();
      if (!listEl || !listEl.classList.contains("is-stacked")) return;
      const cards = Array.from(listEl.querySelectorAll(".ribbon-card"));
      if (!cards.length) return;

      const narrow = listEl.clientWidth <= 600;
      const peek = narrow ? 94 : 100;
      const openGap = 18;
      const cardH = Math.max(...cards.map((c) => c.offsetHeight), narrow ? 158 : 204);
      const openShift = Math.max(0, cardH - peek + openGap);
      const totalH = (cards.length - 1) * peek + cardH + openShift + 16;
      listEl.style.height = `${totalH}px`;

      stackEng.active = true;
      stackEng.listEl = listEl;
      stackEng.cards = cards;
      stackEng.cardH = cardH;
      stackEng.peek = peek;
      stackEng.openGap = openGap;
      stackEng.openShift = openShift;
      stackEng.activeIdx = -1;
      stackEng.pointerY = -1;
      stackEng.states = cards.map((_, i) => {
        const altZ = i % 2 === 0 ? -0.62 : 0.56;
        return {
          y: i * peek,
          vy: 0,
          rotX: 2.1,
          rotZ: altZ,
          scale: 1.0,
          ty: i * peek,
          tRotX: 2.1,
          tRotZ: altZ,
          tScale: 1.0
        };
      });
      cards.forEach((el, i) => applyCardTransform(el, stackEng.states[i], i + 1, false));

      listEl.addEventListener("pointermove", (evt) => {
        if (!stackEng.active || evt.pointerType === "touch") return;
        const rect = listEl.getBoundingClientRect();
        const py = evt.clientY - rect.top;
        stackEng.pointerY = py;
        const n = stackEng.cards.length;
        if (!n || py < 0) return;

        let nextIdx = stackEng.activeIdx;
        if (stackEng.activeIdx === -1) {
          nextIdx = Math.max(0, Math.min(n - 1, Math.floor(py / stackEng.peek)));
        } else {
          const actTop = stackEng.activeIdx * stackEng.peek;
          const actBottom = actTop + stackEng.cardH + 6;
          if (py >= actTop && py <= actBottom) {
            nextIdx = stackEng.activeIdx;
          } else if (py < actTop) {
            nextIdx = Math.max(0, Math.min(stackEng.activeIdx - 1, Math.floor(py / stackEng.peek)));
          } else {
            const belowStart = actTop + stackEng.cardH + stackEng.openGap;
            nextIdx = Math.min(
              n - 1,
              stackEng.activeIdx + 1 + Math.max(0, Math.floor((py - belowStart) / stackEng.peek))
            );
          }
        }
        stackEng.activeIdx = nextIdx;
        kickStackSpring();
      });

      listEl.addEventListener("pointerleave", (evt) => {
        if (!stackEng.active || evt.pointerType === "touch") return;
        stackEng.activeIdx = -1;
        stackEng.pointerY = -1;
        kickStackSpring();
      });

      if (typeof ResizeObserver !== "undefined") {
        let lastW = listEl.clientWidth;
        const ro = new ResizeObserver(() => {
          if (stackEng.active && Math.abs(listEl.clientWidth - lastW) > 6) {
            lastW = listEl.clientWidth;
            initStackEngine(listEl);
          }
        });
        ro.observe(listEl);
        stackEng.ro = ro;
      }
    }

    function updateNavActive() {
      document.querySelectorAll(".nav-tab").forEach((btn) => {
        btn.classList.toggle("active", btn.dataset.tab === state.tab);
      });
    }

    function renderShelf() {
      const books = DATA.books || [];
      if (!books.length) {
        return `
          <div class="empty-card">
            <h2>当前书库还没有可展示的书目</h2>
            <p>先在对话中通过阅读整理技能同步书架或写入笔记文件夹，重新生成即可呈现在此。</p>
          </div>
        `;
      }

      const yearCountMap = new Map();
      for (const b of books) {
        const y = extractBookYear(b);
        if (y) yearCountMap.set(y, (yearCountMap.get(y) || 0) + 1);
      }
      const years = Array.from(yearCountMap.keys()).sort((a, b) => Number(b) - Number(a));
      const effectiveYear = state.filterYear !== "all" && yearCountMap.has(state.filterYear) ? state.filterYear : "all";

      const yearBooks = effectiveYear === "all" ? [] : books.filter((b) => extractBookYear(b) === effectiveYear);
      const monthCountMap = new Map();
      for (const b of yearBooks) {
        const m = extractBookMonth(b);
        if (m) monthCountMap.set(m, (monthCountMap.get(m) || 0) + 1);
      }
      const months = Array.from(monthCountMap.keys()).sort((a, b) => Number(b) - Number(a));
      const showMonths = effectiveYear !== "all" && months.length >= 2;
      const effectiveMonth = showMonths && state.filterMonth !== "all" && monthCountMap.has(state.filterMonth) ? state.filterMonth : "all";

      const themeNames = [];
      const seenTheme = new Set();
      for (const t of DATA.themes || []) {
        if (t.name && !seenTheme.has(t.name)) {
          seenTheme.add(t.name);
          themeNames.push(t.name);
        }
      }
      for (const b of books) {
        for (const t of b.themes || []) {
          if (t && !seenTheme.has(t)) {
            seenTheme.add(t);
            themeNames.push(t);
          }
        }
      }
      const effectiveTheme = state.filterTheme !== "all" && seenTheme.has(state.filterTheme) ? state.filterTheme : "all";

      const matched = books.filter((b) => {
        if (effectiveYear !== "all" && extractBookYear(b) !== effectiveYear) return false;
        if (effectiveMonth !== "all" && extractBookMonth(b) !== effectiveMonth) return false;
        if (effectiveTheme !== "all" && !(b.themes || []).includes(effectiveTheme)) return false;
        return true;
      });

      const canStack = matched.length > 4;
      const useStack = canStack && state.shelfModePref === "stack";
      const hasThemes = themeNames.length > 0;
      const showThemePill = effectiveTheme === "all";

      return `
        <div class="shelf-wrap">
          ${(years.length > 0 || hasThemes || canStack) ? `
            <div class="filter-panel">
              ${(years.length > 0 || canStack) ? `
                <div class="filter-row">
                  <span class="filter-axis-label">年份</span>
                  <div class="filter-chips tabular" role="group" aria-label="按阅读年份筛选">
                    <button type="button" class="f-chip${effectiveYear === "all" ? " is-active" : ""}" data-filter-year="all">
                      全部<span class="f-chip-num">${books.length}</span>
                    </button>
                    ${years.map((y) => `
                      <button type="button" class="f-chip${effectiveYear === y ? " is-active" : ""}" data-filter-year="${esc(y)}">
                        ${esc(y)}<span class="f-chip-num">${yearCountMap.get(y)}</span>
                      </button>
                    `).join("")}
                  </div>
                  <div class="filter-row-right">
                    ${canStack ? `
                      <div class="layout-mini-toggle" role="group" aria-label="多册展示方式">
                        <button type="button" class="layout-mini-btn${state.shelfModePref === "stack" ? " is-active" : ""}" data-shelf-mode="stack">堆叠</button>
                        <button type="button" class="layout-mini-btn${state.shelfModePref === "expand" ? " is-active" : ""}" data-shelf-mode="expand">展开</button>
                      </div>
                    ` : ""}
                  </div>
                </div>
              ` : ""}

              ${showMonths ? `
                <div class="month-substrip tabular" role="group" aria-label="按阅读月份细化">
                  <button type="button" class="m-chip${effectiveMonth === "all" ? " is-active" : ""}" data-filter-month="all">
                    全年<span class="m-chip-num">${yearBooks.length} 册</span>
                  </button>
                  ${months.map((m) => `
                    <button type="button" class="m-chip${effectiveMonth === m ? " is-active" : ""}" data-filter-month="${esc(m)}">
                      ${Number(m)} 月<span class="m-chip-num">${monthCountMap.get(m)} 册</span>
                    </button>
                  `).join("")}
                </div>
              ` : ""}

              ${hasThemes ? `
                <div class="filter-row">
                  <span class="filter-axis-label">主题</span>
                  <div class="filter-chips tabular" role="group" aria-label="按阅读主题筛选">
                    <button type="button" class="f-chip${effectiveTheme === "all" ? " is-active" : ""}" data-filter-theme="all">
                      全部主题
                    </button>
                    ${themeNames.map((t) => `
                      <button type="button" class="f-chip${effectiveTheme === t ? " is-active" : ""}" data-filter-theme="${esc(t)}">
                        ${esc(t)}
                      </button>
                    `).join("")}
                  </div>
                  <div class="filter-row-right"></div>
                </div>
              ` : ""}
            </div>
          ` : ""}

          ${matched.length === 0 ? `
            <div class="empty-card">
              <h2>当前筛选条件下暂无书目</h2>
              <p>可切换其他年份或主题，或点击「全部」查看完整书架。</p>
            </div>
          ` : `
            <div class="ribbon-list${useStack ? " is-stacked" : ""}" id="ribbonList">
              ${matched.map((b, idx) => {
                const covSrc = safeImgUrl(b.cover);
                const wmSrc = safeImgUrl(b.cover_watermark);
                const rDeep = safeCssRgb(b.ribbon_deep, "30, 75, 122");
                const rMid = safeCssRgb(b.ribbon_mid, "45, 95, 150");
                const rTint = safeCssRgb(b.ribbon_tint, "215, 228, 248");
                return `
                <article
                  role="button"
                  tabindex="0"
                  class="ribbon-card"
                  data-open-book="${esc(b.id)}"
                  data-card-idx="${idx}"
                  style="--ribbon-deep: ${esc(rDeep)}; --ribbon-mid: ${esc(rMid)}; --ribbon-tint: ${esc(rTint)};"
                >
                  ${wmSrc ? `<div class="ribbon-wm" style="--wm-img: url('${esc(wmSrc)}');" aria-hidden="true"></div>` : ""}
                  <div class="ribbon-glare" aria-hidden="true"></div>
                  <div class="ribbon-content">
                    <div class="ribbon-eyebrow tabular">
                      <span>${esc(b.read_date)}</span>
                      <span>·</span>
                      <span>${b.highlight_count} 条划线</span>
                      ${showThemePill && b.themes && b.themes.length ? `<span class="ribbon-theme-pill">${esc(b.themes[0])}</span>` : ""}
                    </div>
                    <div class="ribbon-title-row">
                      <h2 class="ribbon-title">《${esc(b.title)}》</h2>
                      ${b.author ? `<span class="ribbon-author">${esc(b.author)}</span>` : ""}
                    </div>
                    ${b.one_liner ? `<p class="ribbon-liner">${esc(b.one_liner)}</p>` : ""}
                  </div>
                  <div class="ribbon-cover-wrap">
                    <div class="book-cover-frame ribbon-cover">
                      ${covSrc ? `<img src="${esc(covSrc)}" alt="《${esc(b.title)}》封面" />` : ""}
                    </div>
                  </div>
                </article>
              `;
              }).join("")}
            </div>
          `}
        </div>
      `;
    }

    function renderBookDetail(book) {
      const related = book.related_comparison_id
        ? (DATA.comparisons || []).find((c) => c.id === book.related_comparison_id)
        : null;
      const researchHtml = renderResearchMarkdown(book.research_markdown);
      const bookCoverSrc = safeImgUrl(book.cover);
      const wereadHref = safeHttpUrl(book.weread_url);
      const doubanHref = safeHttpUrl(book.douban_url);
      const wereadIcon = safeImgUrl(ICONS.weread);
      const doubanIcon = safeImgUrl(ICONS.douban);
      const cardTint = safeCssHex(book.tint_hex, "#DCE5F0");
      const cardRgb = safeCssRgb(book.tint_rgb, "220, 229, 240");

      const bodyHtml = state.bookSubTab === "essay"
        ? `
          ${(book.summary_paras || []).length ? `
            <div class="essay-lead">
              <div class="section-kicker">${(book.sections || []).length ? "全书回顾" : "书目简介"}</div>
              ${(book.summary_paras || []).map((p) => `<p class="essay-p">${esc(p)}</p>`).join("")}
            </div>
          ` : ""}
          ${!(book.sections || []).length && !researchHtml ? `<div class="hl-empty">本书尚未完成内容梳理；可切换至「原始划线」浏览全部摘录，或在对话中开始探讨。</div>` : ""}
          ${(book.sections || []).map((sec, i) => `
            <article class="essay-section">
              <h2 class="essay-h2">
                <span class="essay-num tabular">${String(i + 1).padStart(2, "0")}</span>
                <span>${esc(sec.title)}</span>
              </h2>
              ${sec.quote ? `
                <div class="quote-card">
                  <span class="quote-mark" aria-hidden="true">“</span>
                  <p class="quote-text">${esc(sec.quote)}</p>
                  ${sec.quote_source ? `<div class="quote-src">${esc(sec.quote_source)}</div>` : ""}
                </div>
              ` : ""}
              ${(sec.paragraphs || []).map((p) => `<p class="essay-p">${esc(p)}</p>`).join("")}
            </article>
          `).join("")}
          ${researchHtml ? `
            <section class="research-section" aria-label="延展研究">
              <div class="research-head">
                <h2 class="research-title">延展研究</h2>
              </div>
              <div class="research-body">
                ${researchHtml}
              </div>
            </section>
          ` : ""}
        `
        : (book.highlights && book.highlights.length
          ? `
          <div class="hl-list">
            ${book.highlights.map((h) => `
              <div class="hl-item">
                <div class="hl-ch">${esc(h.chapter)}</div>
                ${h.quote ? `<p class="hl-quote">“${esc(h.quote)}”</p>` : ""}
                ${h.thought ? `<p class="hl-thought">${h.quote ? "批注：" : ""}${esc(h.thought)}</p>` : ""}
              </div>
            `).join("")}
          </div>
        `
          : `<div class="hl-empty">当前笔记暂未收录原始划线。</div>`);

      return `
        <div class="reader-wrap">
          <div class="reader-nav-bar">
            <button type="button" class="back-link" id="backToShelf">← 返回书架</button>
            <div class="reader-source-links">
              ${wereadHref ? `
                <a class="platform-btn is-weread is-compact" href="${esc(wereadHref)}" target="_blank" rel="noopener noreferrer">
                  ${wereadIcon ? `<img class="platform-icon-img" src="${esc(wereadIcon)}" alt="" aria-hidden="true" />` : ""}
                  <span>微信读书</span>
                </a>
              ` : ""}
              ${doubanHref ? `
                <a class="platform-btn is-douban is-compact" href="${esc(doubanHref)}" target="_blank" rel="noopener noreferrer">
                  ${doubanIcon ? `<img class="platform-icon-img" src="${esc(doubanIcon)}" alt="" aria-hidden="true" />` : ""}
                  <span>豆瓣读书</span>
                </a>
              ` : ""}
            </div>
          </div>

          <article class="reading-sheet">
            <header class="book-masthead" style="--card-tint: ${esc(cardTint)}; --card-rgb: ${esc(cardRgb)};">
              ${bookCoverSrc ? `<div class="masthead-bg" style="background-image: url('${esc(bookCoverSrc)}');"></div>` : ""}
              <div class="masthead-veil"></div>
              <div class="book-cover-frame masthead-cover">
                ${bookCoverSrc ? `<img src="${esc(bookCoverSrc)}" alt="《${esc(book.title)}》封面" />` : ""}
              </div>
              <div class="masthead-info">
                <h1 class="masthead-title">《${esc(book.title)}》</h1>
                ${book.subtitle ? `<div class="masthead-sub">${esc(book.subtitle)}</div>` : ""}
                <div class="masthead-meta tabular">
                  ${book.author ? `<span>${esc(book.author)}</span>` : ""}
                  ${book.translator ? `<span>${esc(book.translator)}</span>` : ""}
                  ${book.publisher ? `<span>${esc(book.publisher)}</span>` : ""}
                  <span>${esc(book.read_date)}</span>
                </div>
                ${related ? `
                  <div class="masthead-bridge">
                    <button type="button" class="subtle-chip" data-jump-comp="${esc(related.id)}">
                      主题阅读：${esc(related.tab_title)} →
                    </button>
                  </div>
                ` : ""}
              </div>
            </header>

            <div class="sheet-body">
              <div class="sheet-tabs" role="tablist" aria-label="单书阅读视图">
                <button type="button" role="tab" aria-selected="${state.bookSubTab === "essay"}" class="sheet-tab ${state.bookSubTab === "essay" ? "active" : ""}" data-book-sub="essay">
                  本书内容梳理
                </button>
                <button type="button" role="tab" aria-selected="${state.bookSubTab === "highlights"}" class="sheet-tab tabular ${state.bookSubTab === "highlights" ? "active" : ""}" data-book-sub="highlights">
                  原始划线 (${book.highlight_count})
                </button>
              </div>
              ${bodyHtml}
            </div>
          </article>
        </div>
      `;
    }

    let currentTreeLayout = null;
    let activeCitationsMap = new Map();
    let treeFitRo = null;

    /* 行内引文浮层控制 */
    const citePopover = document.getElementById("citePopover");
    const citePopSource = document.getElementById("citePopSource");
    const citePopText = document.getElementById("citePopText");
    let citeHideTimer = null;
    let activeCiteBtn = null;
    let citePinned = false;

    function positionCitePopover(anchor) {
      const r = anchor.getBoundingClientRect();
      citePopover.hidden = false;
      const popW = citePopover.offsetWidth;
      const popH = citePopover.offsetHeight;
      let left = r.left + r.width / 2 - popW / 2;
      left = Math.max(12, Math.min(window.innerWidth - popW - 12, left));
      let top = r.top - popH - 10;
      if (top < 68 && r.bottom + 10 + popH <= window.innerHeight - 12) {
        top = r.bottom + 10;
      } else if (top < 12) {
        top = r.bottom + 10;
      }
      top = Math.max(12, Math.min(window.innerHeight - popH - 12, top));
      citePopover.style.left = `${Math.round(left)}px`;
      citePopover.style.top = `${Math.round(top)}px`;
    }

    function showCitePopover(btn, pin = false) {
      clearTimeout(citeHideTimer);
      const cid = Number(btn.dataset.citeId);
      const item = activeCitationsMap.get(cid);
      if (!item) return;
      if (activeCiteBtn && activeCiteBtn !== btn) activeCiteBtn.classList.remove("is-open");
      activeCiteBtn = btn;
      activeCiteBtn.classList.add("is-open");
      if (pin) citePinned = true;
      citePopSource.textContent = formatCiteSource(item.book, item.chapter);
      citePopText.textContent = `“${item.text}”`;
      positionCitePopover(btn);
    }

    function scheduleHideCite() {
      if (citePinned) return;
      clearTimeout(citeHideTimer);
      citeHideTimer = setTimeout(() => hideCitePopover(false), 180);
    }

    function hideCitePopover(force = false) {
      if (citePinned && !force) return;
      citePinned = false;
      citePopover.hidden = true;
      if (activeCiteBtn) {
        activeCiteBtn.classList.remove("is-open");
        activeCiteBtn = null;
      }
    }

    citePopover.addEventListener("mouseenter", () => clearTimeout(citeHideTimer));
    citePopover.addEventListener("mouseleave", scheduleHideCite);
    document.addEventListener("click", (e) => {
      if (!citePopover.hidden && !citePopover.contains(e.target) && !e.target.closest(".cite-ref")) {
        hideCitePopover(true);
      }
    });
    window.addEventListener("scroll", () => {
      if (!citePopover.hidden && activeCiteBtn) positionCitePopover(activeCiteBtn);
    }, { passive: true });

    function renderCitedParagraph(text, extraCiteIds) {
      const seenInline = new Set();
      const raw = String(text || "");
      let out = "";
      let lastIdx = 0;
      const re = /\\{\\{(\\d+)\\}\\}|\\[(\\d+)\\]/g;
      let m;
      while ((m = re.exec(raw)) !== null) {
        if (m.index > lastIdx) out += esc(raw.slice(lastIdx, m.index));
        const cid = Number(m[1] || m[2]);
        if (activeCitationsMap.has(cid)) {
          seenInline.add(cid);
          out += `<button type="button" class="cite-ref" data-cite-id="${cid}" aria-label="查看引文 ${cid}">${cid}</button>`;
        } else {
          out += esc(m[0]);
        }
        lastIdx = m.index + m[0].length;
      }
      if (lastIdx < raw.length) out += esc(raw.slice(lastIdx));
      for (const cid of extraCiteIds || []) {
        if (activeCitationsMap.has(cid) && !seenInline.has(cid)) {
          seenInline.add(cid);
          out += `<button type="button" class="cite-ref" data-cite-id="${cid}" aria-label="查看引文 ${cid}">${cid}</button>`;
        }
      }
      return out;
    }

    /* 桌面阻尼封面轮播（>= 5 册） */
    const car = {
      rafId: null,
      books: [],
      pos: 0,
      target: 0,
      vel: 0,
      dragging: false,
      dragMoved: false,
      startX: 0,
      startPos: 0,
      lastTs: 0,
      cards: [],
      prevBtn: null,
      nextBtn: null
    };

    function stopCarousel() {
      if (car.rafId !== null) {
        cancelAnimationFrame(car.rafId);
        car.rafId = null;
      }
    }

    function paintCarousel() {
      const spacing = 82;
      const p = car.pos;
      const centerIdx = Math.max(0, Math.min(car.books.length - 1, Math.round(p)));
      car.cards.forEach((el, i) => {
        const d = i - p;
        const absD = Math.abs(d);
        const x = d * spacing - Math.sign(d) * Math.min(absD, 3) * 5;
        const y = Math.min(12, absD * absD * 2.4);
        const scale = Math.max(0.72, 1.06 - absD * 0.13);
        const rotY = Math.max(-22, Math.min(22, -d * 8.5));
        const op = Math.max(0.22, 1 - absD * 0.22);
        const z = 20 - Math.round(absD * 4);
        el.style.transform = `translate3d(${x.toFixed(2)}px, ${y.toFixed(2)}px, 0) rotateY(${rotY.toFixed(2)}deg) scale(${scale.toFixed(4)})`;
        el.style.opacity = op.toFixed(3);
        el.style.zIndex = String(z);
        el.classList.toggle("is-center", i === centerIdx);
      });
      if (car.prevBtn) car.prevBtn.disabled = centerIdx <= 0;
      if (car.nextBtn) car.nextBtn.disabled = centerIdx >= car.books.length - 1;
    }

    function kickCarousel() {
      if (car.rafId !== null) return;
      car.lastTs = 0;
      const tick = (ts) => {
        const dt = car.lastTs ? Math.min((ts - car.lastTs) / 1000, 0.04) : 0.016;
        car.lastTs = ts;
        if (!car.dragging) {
          const stiffness = 210;
          const damping = 30;
          const acc = (car.target - car.pos) * stiffness - car.vel * damping;
          car.vel += acc * dt;
          car.pos += car.vel * dt;
          if (Math.abs(car.target - car.pos) < 0.002 && Math.abs(car.vel) < 0.008) {
            car.pos = car.target;
            car.vel = 0;
            paintCarousel();
            car.rafId = null;
            return;
          }
        }
        paintCarousel();
        car.rafId = requestAnimationFrame(tick);
      };
      car.rafId = requestAnimationFrame(tick);
    }

    function initHeroCarousel(books) {
      stopCarousel();
      const stage = document.getElementById("carStage");
      if (!stage || !books || books.length < 5) return;
      const midIdx = Math.floor((books.length - 1) / 2);
      car.books = books;
      car.cards = Array.from(stage.querySelectorAll(".carousel-card"));
      car.prevBtn = document.getElementById("carPrev");
      car.nextBtn = document.getElementById("carNext");
      car.pos = midIdx;
      car.target = midIdx;
      car.vel = 0;
      paintCarousel();

      const snapTo = (idx) => {
        car.target = Math.max(0, Math.min(books.length - 1, idx));
        kickCarousel();
      };
      if (car.prevBtn) car.prevBtn.addEventListener("click", () => snapTo(Math.round(car.target) - 1));
      if (car.nextBtn) car.nextBtn.addEventListener("click", () => snapTo(Math.round(car.target) + 1));
      car.cards.forEach((btn, idx) => {
        btn.addEventListener("click", () => {
          if (car.dragMoved) return;
          if (Math.round(car.target) === idx) {
            openBook(books[idx].id);
          } else {
            snapTo(idx);
          }
        });
      });

      stage.addEventListener("pointerdown", (e) => {
        car.dragging = true;
        car.dragMoved = false;
        car.startX = e.clientX;
        car.startPos = car.pos;
        car.vel = 0;
        stage.classList.add("is-dragging");
        stage.setPointerCapture(e.pointerId);
      });
      stage.addEventListener("pointermove", (e) => {
        if (!car.dragging) return;
        const dx = e.clientX - car.startX;
        if (Math.abs(dx) > 6) car.dragMoved = true;
        const raw = car.startPos - dx / 115;
        car.pos = Math.max(-0.28, Math.min(books.length - 0.72, raw));
        paintCarousel();
      });
      const endDrag = () => {
        if (!car.dragging) return;
        car.dragging = false;
        stage.classList.remove("is-dragging");
        snapTo(Math.round(car.pos));
      };
      stage.addEventListener("pointerup", endDrag);
      stage.addEventListener("pointercancel", endDrag);

      let wheelAcc = 0;
      stage.addEventListener("wheel", (e) => {
        const delta = Math.abs(e.deltaX) > Math.abs(e.deltaY) ? e.deltaX : e.deltaY;
        if (Math.abs(delta) < 2) return;
        e.preventDefault();
        wheelAcc += delta;
        if (Math.abs(wheelAcc) >= 42) {
          snapTo(Math.round(car.target) + (wheelAcc > 0 ? 1 : -1));
          wheelAcc = 0;
        }
      }, { passive: false });
    }

    /* 思想脉络矢量树 HTML 构建 & 灯箱控制 */
    function buildTreeHtml(layout, prefix, focusId, interactive) {
      const hiSet = interactive ? getBranchNodeSet(layout.items, focusId) : null;
      return `
        <svg class="tree-links-svg" width="${layout.width}" height="${layout.height}" viewBox="0 0 ${layout.width} ${layout.height}" aria-hidden="true">
          <defs>
            ${Object.entries(REL_META).map(([k, m]) => `
              <marker id="${prefix}-arr-${k}" viewBox="0 0 10 10" refX="7.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto">
                <path d="M 1.5 1.6 L 8.5 5 L 1.5 8.4 Z" fill="${m.color}" />
              </marker>
            `).join("")}
          </defs>
          ${layout.edges.map((e) => {
            const isHi = Boolean(hiSet && hiSet.has(e.from) && hiSet.has(e.to));
            const isDim = Boolean(hiSet && !isHi);
            return `<path class="tree-edge${isHi ? " is-hi" : ""}${isDim ? " is-dim" : ""}" d="${e.d}" stroke="${e.color}"${e.relKey === "counter" ? ` stroke-dasharray="6 4"` : ""} marker-end="url(#${prefix}-arr-${e.relKey})" />`;
          }).join("")}
        </svg>
        ${layout.items.map((item) => {
          const pos = layout.positions[item.id];
          const node = item.raw;
          const isFoc = interactive && focusId === item.id;
          const isDim = Boolean(hiSet && !hiSet.has(item.id));
          let footerHtml = "";
          if (interactive) {
            if (node.kind === "read" && node.book_id) {
              footerHtml = `<button type="button" class="tn-read-link" data-lb-open-book="${esc(node.book_id)}"><span class="status-dot" aria-hidden="true"></span>已读 · 查看笔记 →</button>`;
            } else if (node.kind === "extended") {
              footerHtml = `<button type="button" class="tn-read-link is-extended" data-lb-jump-ext="1">查看思辨书单 →</button>`;
            }
          } else if (node.kind === "read") {
            footerHtml = `<span class="tn-status"><span class="status-dot" aria-hidden="true"></span>书架已读</span>`;
          } else if (node.kind === "extended") {
            footerHtml = `<span class="tn-status is-extended">思辨书单</span>`;
          }
          return `
            <article class="tree-node${interactive ? " is-interactive" : ""}${isFoc ? " is-focused" : ""}${isDim ? " is-dim" : ""}" data-nid="${esc(item.id)}"
              style="left: ${pos.x}px; top: ${pos.y}px; width: ${pos.w}px; height: ${pos.h}px;">
              <div class="tn-top">
                <span class="tn-era tabular">${esc(node.era)}</span>
                <span class="rel-badge is-${item.relKey}">${esc(item.relLabel)}</span>
              </div>
              <h4 class="tn-title">${esc(node.title)}</h4>
              ${node.author ? `<div class="tn-author">${esc(node.author)}</div>` : ""}
              ${node.summary ? `<p class="tn-summary">${esc(node.summary)}</p>` : ""}
              ${footerHtml}
            </article>
          `;
        }).join("")}
      `;
    }

    function fitEmbeddedTree() {
      const vp = document.getElementById("treeViewport");
      const layer = document.getElementById("treeFitLayer");
      if (!vp || !layer || !currentTreeLayout) return;
      const availW = Math.max(200, vp.clientWidth - 28);
      const availH = Math.max(160, vp.clientHeight - 24);
      const scale = Math.min(1, availW / currentTreeLayout.width, availH / currentTreeLayout.height);
      layer.style.transform = `scale(${scale.toFixed(4)})`;
    }

    const lbBackdrop = document.getElementById("lightboxBackdrop");
    const lbCanvas = document.getElementById("lightboxCanvas");
    const lbWorld = document.getElementById("lightboxWorld");
    const lbZoomReset = document.getElementById("lbZoomReset");
    const lbFooter = document.getElementById("lightboxFooter");
    const lbState = { scale: 1, x: 0, y: 0, panning: false, sx: 0, sy: 0, ox: 0, oy: 0 };

    function applyLbTransform() {
      lbWorld.style.transform = `translate3d(${lbState.x.toFixed(1)}px, ${lbState.y.toFixed(1)}px, 0) scale(${lbState.scale.toFixed(3)})`;
      lbZoomReset.textContent = `${Math.round(lbState.scale * 100)}%`;
    }

    function renderLightboxTree() {
      if (!currentTreeLayout) return;
      lbWorld.style.width = `${currentTreeLayout.width}px`;
      lbWorld.style.height = `${currentTreeLayout.height}px`;
      lbWorld.innerHTML = buildTreeHtml(currentTreeLayout, "st-lb", state.lbFocusedId, true);
      lbWorld.querySelectorAll(".tree-node").forEach((el) => {
        el.addEventListener("click", (e) => {
          e.stopPropagation();
          state.lbFocusedId = state.lbFocusedId === el.dataset.nid ? null : el.dataset.nid;
          renderLightboxTree();
        });
      });
      lbWorld.querySelectorAll("[data-lb-open-book]").forEach((btn) => {
        btn.addEventListener("click", (e) => {
          e.stopPropagation();
          closeLightbox();
          openBook(btn.dataset.lbOpenBook);
        });
      });
      lbWorld.querySelectorAll("[data-lb-jump-ext]").forEach((btn) => {
        btn.addEventListener("click", (e) => {
          e.stopPropagation();
          closeLightbox();
          state.tab = "extended";
          state.bookId = null;
          render();
          window.scrollTo({ top: 0, behavior: "smooth" });
        });
      });
    }

    function resetLightboxView() {
      if (!currentTreeLayout) return;
      const cw = lbCanvas.clientWidth;
      const ch = lbCanvas.clientHeight;
      const s = Math.min(1.0, (cw - 48) / currentTreeLayout.width, (ch - 48) / currentTreeLayout.height);
      lbState.scale = Math.max(0.55, s);
      lbState.x = (cw - currentTreeLayout.width * lbState.scale) / 2;
      lbState.y = (ch - currentTreeLayout.height * lbState.scale) / 2;
      applyLbTransform();
    }

    function openLightbox() {
      if (!currentTreeLayout) return;
      hideCitePopover(true);
      state.lbFocusedId = null;
      const hasCounter = currentTreeLayout.edges.some((e) => e.relKey === "counter");
      lbFooter.innerHTML = `
        <div class="lb-legend">
          <span class="lb-legend-item"><span class="lb-line" aria-hidden="true"></span>延续发展</span>
          <span class="lb-legend-item"><span class="lb-line is-revise" aria-hidden="true"></span>修正转向</span>
          <span class="lb-legend-item"><span class="lb-line is-parallel" aria-hidden="true"></span>并行路线</span>
          ${hasCounter ? `<span class="lb-legend-item"><span class="lb-line is-counter" aria-hidden="true"></span>反方观点</span>` : ""}
          <span class="lb-legend-item"><span class="status-dot" style="color:var(--accent);" aria-hidden="true"></span>书架已读</span>
        </div>
      `;
      lbBackdrop.hidden = false;
      renderLightboxTree();
      requestAnimationFrame(resetLightboxView);
    }

    function closeLightbox() { lbBackdrop.hidden = true; }

    document.getElementById("lbClose").addEventListener("click", closeLightbox);
    lbBackdrop.addEventListener("click", (e) => { if (e.target === lbBackdrop) closeLightbox(); });
    document.getElementById("lbZoomIn").addEventListener("click", () => {
      lbState.scale = Math.min(1.6, lbState.scale + 0.15);
      applyLbTransform();
    });
    document.getElementById("lbZoomOut").addEventListener("click", () => {
      lbState.scale = Math.max(0.45, lbState.scale - 0.15);
      applyLbTransform();
    });
    lbZoomReset.addEventListener("click", resetLightboxView);
    lbCanvas.addEventListener("pointerdown", (e) => {
      if (e.target.closest(".tree-node")) return;
      lbState.panning = true;
      lbState.sx = e.clientX;
      lbState.sy = e.clientY;
      lbState.ox = lbState.x;
      lbState.oy = lbState.y;
      lbCanvas.classList.add("is-panning");
      lbCanvas.setPointerCapture(e.pointerId);
    });
    lbCanvas.addEventListener("pointermove", (e) => {
      if (!lbState.panning) return;
      lbState.x = lbState.ox + (e.clientX - lbState.sx);
      lbState.y = lbState.oy + (e.clientY - lbState.sy);
      applyLbTransform();
    });
    const endLbPan = () => {
      if (!lbState.panning) return;
      lbState.panning = false;
      lbCanvas.classList.remove("is-panning");
    };
    lbCanvas.addEventListener("pointerup", endLbPan);
    lbCanvas.addEventListener("pointercancel", endLbPan);
    lbCanvas.addEventListener("wheel", (e) => {
      e.preventDefault();
      const step = e.deltaY < 0 ? 0.1 : -0.1;
      lbState.scale = Math.max(0.45, Math.min(1.6, lbState.scale + step));
      applyLbTransform();
    }, { passive: false });

    /* 窄屏主题抽屉 */
    const drawerBackdrop = document.getElementById("drawerBackdrop");
    const drawerSearch = document.getElementById("drawerTopicSearch");
    const drawerList = document.getElementById("drawerTopicList");

    function buildTopicListHtml() {
      const comparisons = DATA.comparisons || [];
      const q = String(state.topicSearch || "").trim().toLowerCase();
      const filtered = comparisons.filter((c) => {
        if (!q) return true;
        const cat = resolveTopicCategory(c).toLowerCase();
        return (
          c.tab_title.toLowerCase().includes(q) ||
          c.headline.toLowerCase().includes(q) ||
          cat.includes(q) ||
          (c.themes || []).some((t) => t.toLowerCase().includes(q))
        );
      });
      if (!filtered.length) return `<div class="sidebar-empty">未找到匹配的主题</div>`;
      const groups = new Map();
      for (const c of filtered) {
        const g = resolveTopicCategory(c);
        if (!groups.has(g)) groups.set(g, []);
        groups.get(g).push(c);
      }
      return Array.from(groups.entries()).map(([gName, items]) => {
        const isOpen = Boolean(q) || state.expandedGroups.has(gName);
        return `
          <div class="sidebar-group${isOpen ? " is-open" : ""}">
            <button type="button" class="sidebar-group-toggle" data-toggle-group="${esc(gName)}" aria-expanded="${isOpen}">
              <span class="sidebar-group-left">
                <svg class="group-chevron" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" aria-hidden="true">
                  <path d="M9 6l6 6-6 6" stroke-linecap="round" stroke-linejoin="round" />
                </svg>
                <span class="sidebar-group-label">${esc(gName)}</span>
              </span>
              <span class="sidebar-group-cnt tabular">${items.length}</span>
            </button>
            <div class="sidebar-group-items"${isOpen ? "" : " hidden"}>
              ${items.map((c) => `
                <button type="button" class="sidebar-item${c.id === state.comparisonId ? " is-active" : ""}" data-comp-id="${esc(c.id)}">
                  <span class="sidebar-item-name">${esc(c.tab_title)}</span>
                </button>
              `).join("")}
            </div>
          </div>
        `;
      }).join("");
    }

    function bindSidebarListEvents(container, closeOnSelect) {
      if (!container) return;
      container.querySelectorAll("[data-toggle-group]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const g = btn.dataset.toggleGroup;
          if (state.expandedGroups.has(g)) state.expandedGroups.delete(g);
          else state.expandedGroups.add(g);
          syncTopicSidebars();
        });
      });
      container.querySelectorAll("[data-comp-id]").forEach((btn) => {
        btn.addEventListener("click", () => {
          state.comparisonId = btn.dataset.compId;
          const matched = (DATA.comparisons || []).find((c) => c.id === state.comparisonId);
          if (matched) state.expandedGroups.add(resolveTopicCategory(matched));
          state.footnotesOpen = false;
          if (closeOnSelect) closeDrawer();
          render();
          window.scrollTo({ top: 0, behavior: "smooth" });
        });
      });
    }

    function syncTopicSidebars() {
      const html = buildTopicListHtml();
      const desktopList = document.getElementById("desktopTopicList");
      if (desktopList) {
        desktopList.innerHTML = html;
        bindSidebarListEvents(desktopList, false);
      }
      drawerList.innerHTML = html;
      bindSidebarListEvents(drawerList, true);
    }

    function openDrawer() {
      drawerSearch.value = state.topicSearch;
      syncTopicSidebars();
      drawerBackdrop.hidden = false;
      drawerSearch.focus();
    }

    function closeDrawer() { drawerBackdrop.hidden = true; }

    document.getElementById("closeDrawerBtn").addEventListener("click", closeDrawer);
    drawerBackdrop.addEventListener("click", (e) => { if (e.target === drawerBackdrop) closeDrawer(); });
    drawerSearch.addEventListener("input", (e) => {
      state.topicSearch = e.target.value;
      const ds = document.getElementById("desktopTopicSearch");
      if (ds) ds.value = state.topicSearch;
      syncTopicSidebars();
    });

    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") {
        hideCitePopover(true);
        if (!lbBackdrop.hidden) closeLightbox();
        if (!drawerBackdrop.hidden) closeDrawer();
      }
    });

    function renderComparisons() {
      const comparisons = DATA.comparisons || [];
      if (!comparisons.length) {
        currentTreeLayout = null;
        activeCitationsMap = new Map();
        return `
          <div class="subview-narrow">
            <div class="page-head-row">
              <div class="page-title-group">
                <h1 class="page-title">主题阅读</h1>
              </div>
            </div>
            <div class="empty-card">
              <h2>还没有主题阅读文章</h2>
              <p>在阅读文件夹的「主题阅读」子目录中保存跨书梳理与思想脉络笔记后，将自动呈现在此。</p>
            </div>
          </div>
        `;
      }

      const essay = comparisons.find((c) => c.id === state.comparisonId) || comparisons[0];
      state.comparisonId = essay.id;
      state.expandedGroups.add(resolveTopicCategory(essay));

      const coverBooks = [];
      const seenIds = new Set();
      const candidateIds = Array.isArray(essay.book_ids) && essay.book_ids.length
        ? essay.book_ids
        : [essay.book_a_id, essay.book_b_id];
      for (const bid of candidateIds) {
        const bk = bid ? bookMap.get(bid) : null;
        if (bk && !seenIds.has(bk.id)) {
          seenIds.add(bk.id);
          coverBooks.push(bk);
        }
      }

      const lineage = essay.lineage || [];
      currentTreeLayout = lineage.length ? computeLineageTreeLayout(lineage) : null;
      const { list: citationsList, map: citationsMap } = normalizeCitations(essay.citations);
      activeCitationsMap = citationsMap;
      const coreClaims = resolveCoreClaims(essay);
      const synthParas = String(essay.synthesis || "").trim().split(/\\n{2,}/).map((s) => s.trim()).filter(Boolean);
      const supplementParas = Array.isArray(essay.supplements) && essay.supplements.length
        ? essay.supplements.map((s) => String(s || "").trim()).filter(Boolean)
        : String(essay.user_notes || "").trim().split(/\\n{2,}/).map((s) => s.trim()).filter(Boolean);

      const chapterLabels = ["一", "二", "三", "四", "五"];
      let secIdx = 0;
      const nextChapter = (name) => `${chapterLabels[secIdx++] || String(secIdx)}、${name}`;

      let coversHtml = "";
      if (coverBooks.length > 0 && coverBooks.length <= 4) {
        coversHtml = `
          <div class="covers-static-row">
            ${coverBooks.map((bk) => {
              const bkCoverSrc = safeImgUrl(bk.cover);
              return `
              <button type="button" class="cover-static-btn" data-open-book="${esc(bk.id)}" title="查看《${esc(bk.title)}》笔记">
                <div class="book-cover-frame cover-static-box">
                  ${bkCoverSrc ? `<img src="${esc(bkCoverSrc)}" alt="《${esc(bk.title)}》封面" />` : ""}
                </div>
                <span class="cover-static-title">${esc(bk.title)}</span>
              </button>
            `;
            }).join("")}
          </div>
        `;
      } else if (coverBooks.length >= 5) {
        coversHtml = `
          <div class="carousel-shell">
            <button type="button" class="carousel-arrow is-prev" id="carPrev" aria-label="上一本书">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M15 18l-6-6 6-6" stroke-linecap="round" stroke-linejoin="round"/></svg>
            </button>
            <button type="button" class="carousel-arrow is-next" id="carNext" aria-label="下一本书">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M9 18l6-6-6-6" stroke-linecap="round" stroke-linejoin="round"/></svg>
            </button>
            <div class="carousel-stage" id="carStage">
              ${coverBooks.map((bk, idx) => {
                const bkCoverSrc = safeImgUrl(bk.cover);
                return `
                <button type="button" class="carousel-card" data-car-idx="${idx}" title="${esc(bk.title)}" aria-label="${esc(bk.title)}">
                  <div class="book-cover-frame">
                    ${bkCoverSrc ? `<img src="${esc(bkCoverSrc)}" alt="《${esc(bk.title)}》封面" />` : ""}
                  </div>
                </button>
              `;
              }).join("")}
            </div>
          </div>
        `;
      }

      return `
        <div class="thematic-layout${state.railCollapsed ? " is-rail-collapsed" : ""}" id="thematicLayout">
          <aside class="topic-sidebar" aria-label="主题目录">
            <div class="sidebar-head">
              <div class="sidebar-title-wrap">
                <h2 class="sidebar-title">主题目录</h2>
              </div>
              <button type="button" class="rail-toggle-btn" id="collapseRailBtn" title="收起侧栏" aria-label="收起侧栏">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true">
                  <rect x="3" y="4" width="18" height="16" rx="2" />
                  <line x1="9" y1="4" x2="9" y2="20" />
                  <path d="M15 9l-3 3 3 3" stroke-linecap="round" stroke-linejoin="round" />
                </svg>
              </button>
            </div>
            <div class="sidebar-search-wrap">
              <svg class="sidebar-search-icon" width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
                <circle cx="11" cy="11" r="7" />
                <path d="M20 20l-3.5-3.5" stroke-linecap="round" />
              </svg>
              <input type="search" class="sidebar-search" id="desktopTopicSearch" placeholder="搜索主题" autocomplete="off" value="${esc(state.topicSearch)}" />
            </div>
            <div class="sidebar-list" id="desktopTopicList">${buildTopicListHtml()}</div>
          </aside>

          <div class="reading-column">
            <div class="reading-rail-bar">
              <button type="button" class="open-rail-btn" id="openRailBtn">
                <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true">
                  <rect x="3" y="4" width="18" height="16" rx="2" />
                  <line x1="9" y1="4" x2="9" y2="20" />
                </svg>
                <span>主题目录</span>
              </button>
            </div>

            <article class="reading-sheet">
              <header class="topic-hero">
                ${coversHtml}
                <h1 class="topic-headline">${esc(essay.headline)}</h1>
              </header>

              <div class="reading-body">
                ${currentTreeLayout ? `
                  <section>
                    <div class="chapter-head">
                      <h2 class="chapter-title">${nextChapter("思想脉络")}</h2>
                    </div>
                    <div class="tree-viewport" id="treeViewport" role="button" tabindex="0" aria-label="点击查看完整思想脉络图">
                      <div class="tree-fit-layer" id="treeFitLayer" style="width:${currentTreeLayout.width}px;height:${currentTreeLayout.height}px;">
                        ${buildTreeHtml(currentTreeLayout, "st-emb", null, false)}
                      </div>
                      <span class="viewport-expand-icon" aria-hidden="true">
                        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                          <path d="M15 3h6v6M9 21H3v-6M21 3l-7 7M3 21l7-7" stroke-linecap="round" stroke-linejoin="round" />
                        </svg>
                      </span>
                    </div>
                  </section>
                ` : ""}

                ${coreClaims.length ? `
                  <section>
                    <div class="chapter-head">
                      <h2 class="chapter-title">${nextChapter("核心主张")}</h2>
                    </div>
                    <div class="essay-blocks">
                      ${coreClaims.map((blk) => {
                        const paras = String(blk.body || "").trim().split(/\\n{2,}/).map((s) => s.trim()).filter(Boolean);
                        const hasInline = /\\{\\{\\d+\\}\\}|\\[\\d+\\]/.test(String(blk.body || ""));
                        return `
                          <div class="essay-subblock">
                            ${blk.title ? `<h3 class="essay-subhead">${esc(blk.title)}</h3>` : ""}
                            ${paras.map((para, pIdx) => `<p class="essay-p">${renderCitedParagraph(para, !hasInline && pIdx === paras.length - 1 ? blk.cite_ids : undefined)}</p>`).join("")}
                          </div>
                        `;
                      }).join("")}
                    </div>
                  </section>
                ` : ""}

                ${(essay.clashes || []).length ? `
                  <section>
                    <div class="chapter-head">
                      <h2 class="chapter-title">${nextChapter("核心分歧")}</h2>
                    </div>
                    <div class="essay-blocks">
                      ${essay.clashes.map((c) => {
                        const paras = String(c.body || "").trim().split(/\\n{2,}/).map((s) => s.trim()).filter(Boolean);
                        return `
                          <div class="essay-subblock">
                            <h3 class="essay-subhead">${esc(c.title)}</h3>
                            ${paras.map((para) => `<p class="essay-p">${renderCitedParagraph(para)}</p>`).join("")}
                          </div>
                        `;
                      }).join("")}
                    </div>
                  </section>
                ` : ""}

                ${(synthParas.length || supplementParas.length || citationsList.length) ? `
                  <section>
                    ${synthParas.length ? `
                      <div class="chapter-head">
                        <h2 class="chapter-title">${nextChapter("综合判断")}</h2>
                      </div>
                      <div class="essay-subblock">
                        ${synthParas.map((p) => `<p class="essay-p">${renderCitedParagraph(p)}</p>`).join("")}
                      </div>
                    ` : ""}
                    ${supplementParas.length ? `
                      <div class="chapter-head">
                        <h2 class="chapter-title">${nextChapter("我的补充")}</h2>
                      </div>
                      <div class="essay-subblock">
                        ${supplementParas.map((p) => `<p class="essay-p">${renderCitedParagraph(p)}</p>`).join("")}
                      </div>
                    ` : ""}
                    ${citationsList.length ? `
                      <div class="footnotes-drawer">
                        <button type="button" class="footnotes-toggle tabular" id="footnotesToggle" aria-expanded="${state.footnotesOpen}">
                          <svg class="footnotes-chevron" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
                            <path d="M9 6l6 6-6 6" stroke-linecap="round" stroke-linejoin="round" />
                          </svg>
                          <span>原文引证</span>
                        </button>
                        <ol class="footnotes-list" id="footnotesList"${state.footnotesOpen ? "" : " hidden"}>
                          ${citationsList.map((ci) => `
                            <li class="footnote-row">
                              <span class="footnote-num tabular">[${ci.id}]</span>
                              <div>
                                <p class="footnote-quote">“${esc(ci.text)}”</p>
                                <div class="footnote-meta">${esc(formatCiteSource(ci.book, ci.chapter))}</div>
                              </div>
                            </li>
                          `).join("")}
                        </ol>
                      </div>
                    ` : ""}
                  </section>
                ` : ""}
              </div>
            </article>
          </div>
        </div>
      `;
    }

    function renderExtended() {
      const extendedBooks = DATA.extended_books || [];
      if (!extendedBooks.length) {
        return `
          <div class="subview-narrow">
            <div class="page-head-row">
              <div class="page-title-group">
                <h1 class="page-title">思辨书单</h1>
              </div>
            </div>
            <div class="empty-card">
              <h2>还没有思辨书单记录</h2>
              <p>在阅读文件夹中写入「思辨书单.md」，即可集中展示针对同一议题另一立场的推荐书目与平台链接。</p>
            </div>
          </div>
        `;
      }
      return `
        <div class="subview-narrow">
          <div class="page-head-row">
            <div class="page-title-group">
              <h1 class="page-title">思辨书单</h1>
            </div>
          </div>
          <p class="subview-lead">
            针对已读书目的常见观点，补充不同立场与反例视角的延伸书目，帮助拓宽思考边界。
          </p>

          <div class="counter-stack">
            ${extendedBooks.map((item) => {
              const subInfo = parseCounterSubtitle(item.subtitle);
              const cleanTitle = stripBookMarks(item.title);
              const metaLine = [item.author, item.publisher].filter(Boolean).map(esc).join(" · ");
              const againstList = (item.against_books || []).map((b) => stripBookMarks(b)).filter(Boolean);
              const contrastProse = resolveContrastProse(item);
              const itemCoverSrc = safeImgUrl(item.cover);
              const cDeep = safeCssRgb(item.ribbon_deep, "30, 75, 122");
              const cTint = safeCssRgb(item.tint_rgb, "220, 229, 240");
              const itemDoubanHref = safeHttpUrl(item.douban_url);
              const itemWereadHref = safeHttpUrl(item.weread_url);
              const doubanIcon = safeImgUrl(ICONS.douban);
              const wereadIcon = safeImgUrl(ICONS.weread);
              return `
                <article class="counter-card" style="--c-deep: ${esc(cDeep)}; --c-tint: ${esc(cTint)};">
                  ${itemCoverSrc ? `<div class="counter-bg" style="background-image: url('${esc(itemCoverSrc)}');" aria-hidden="true"></div>` : ""}
                  <div class="counter-veil" aria-hidden="true"></div>
                  <div class="counter-left">
                    <div class="book-cover-frame counter-cover">
                      ${itemCoverSrc ? `<img src="${esc(itemCoverSrc)}" alt="${esc(cleanTitle)}封面" />` : ""}
                    </div>
                  </div>
                  <div class="counter-right">
                    <div class="counter-top-row">
                      <div>
                        <h2 class="counter-clean-title">${esc(cleanTitle)}</h2>
                        ${subInfo ? `<div class="${subInfo.isLatin ? "counter-en-title" : "counter-sub-zh"}">${esc(subInfo.text)}</div>` : ""}
                        ${metaLine ? `<div class="counter-meta-line">${metaLine}</div>` : ""}
                      </div>
                      ${againstList.length ? `<span class="against-pill">关联已读：${againstList.map(esc).join("、")}</span>` : ""}
                    </div>
                    ${contrastProse ? `<p class="counter-contrast-prose">${esc(contrastProse)}</p>` : ""}
                    <div class="counter-foot-actions">
                      ${itemDoubanHref ? `
                        <a class="platform-btn is-douban" href="${esc(itemDoubanHref)}" target="_blank" rel="noopener noreferrer">
                          ${doubanIcon ? `<img class="platform-icon-img" src="${esc(doubanIcon)}" alt="" aria-hidden="true" />` : ""}
                          <span>豆瓣读书</span>
                          ${PLATFORM_CHEVRON_SVG}
                        </a>
                      ` : ""}
                      ${itemWereadHref ? `
                        <a class="platform-btn is-weread" href="${esc(itemWereadHref)}" target="_blank" rel="noopener noreferrer">
                          ${wereadIcon ? `<img class="platform-icon-img" src="${esc(wereadIcon)}" alt="" aria-hidden="true" />` : ""}
                          <span>微信读书</span>
                          ${PLATFORM_CHEVRON_SVG}
                        </a>
                      ` : ""}
                    </div>
                  </div>
                </article>
              `;
            }).join("")}
          </div>
        </div>
      `;
    }

    function openBook(bookId) {
      const bk = bookMap.get(bookId);
      if (!bk) return;
      state.tab = "shelf";
      state.bookId = bookId;
      state.bookSubTab = (!bk.sections || !bk.sections.length) && bk.highlights && bk.highlights.length
        ? "highlights"
        : "essay";
      render();
      window.scrollTo({ top: 0, behavior: "smooth" });
    }

    function render() {
      stopStackEngine();
      stopCarousel();
      hideCitePopover(true);
      if (treeFitRo) {
        treeFitRo.disconnect();
        treeFitRo = null;
      }
      updateNavActive();
      if (state.tab === "shelf") {
        appEl.innerHTML = (state.bookId && bookMap.has(state.bookId))
          ? renderBookDetail(bookMap.get(state.bookId))
          : renderShelf();
      } else if (state.tab === "comparisons") {
        appEl.innerHTML = renderComparisons();
      } else {
        appEl.innerHTML = renderExtended();
      }
      bindEvents();
      const ribbonList = document.getElementById("ribbonList");
      if (ribbonList && ribbonList.classList.contains("is-stacked")) {
        initStackEngine(ribbonList);
      }
      if (state.tab === "comparisons") {
        const comparisons = DATA.comparisons || [];
        const essay = comparisons.find((c) => c.id === state.comparisonId) || comparisons[0];
        if (essay) {
          const ids = Array.isArray(essay.book_ids) && essay.book_ids.length
            ? essay.book_ids
            : [essay.book_a_id, essay.book_b_id];
          const cBooks = [];
          const seen = new Set();
          for (const bid of ids) {
            const bk = bid ? bookMap.get(bid) : null;
            if (bk && !seen.has(bk.id)) {
              seen.add(bk.id);
              cBooks.push(bk);
            }
          }
          initHeroCarousel(cBooks);
        }
        requestAnimationFrame(fitEmbeddedTree);
        const vp = document.getElementById("treeViewport");
        if (vp && typeof ResizeObserver !== "undefined") {
          treeFitRo = new ResizeObserver(() => fitEmbeddedTree());
          treeFitRo.observe(vp);
        }
      }
    }

    function bindEvents() {
      appEl.querySelectorAll("[data-filter-year]").forEach((btn) => {
        btn.addEventListener("click", () => {
          state.filterYear = btn.dataset.filterYear;
          state.filterMonth = "all";
          render();
        });
      });

      appEl.querySelectorAll("[data-filter-month]").forEach((btn) => {
        btn.addEventListener("click", () => {
          state.filterMonth = btn.dataset.filterMonth;
          render();
        });
      });

      appEl.querySelectorAll("[data-filter-theme]").forEach((btn) => {
        btn.addEventListener("click", () => {
          state.filterTheme = btn.dataset.filterTheme;
          render();
        });
      });

      appEl.querySelectorAll("[data-shelf-mode]").forEach((btn) => {
        btn.addEventListener("click", () => {
          state.shelfModePref = btn.dataset.shelfMode;
          render();
        });
      });

      appEl.querySelectorAll(".ribbon-card").forEach((card) => {
        card.addEventListener("pointermove", (e) => {
          if (e.pointerType === "touch") return;
          const r = card.getBoundingClientRect();
          if (r.width > 0 && r.height > 0) {
            card.style.setProperty("--mx", `${(((e.clientX - r.left) / r.width) * 100).toFixed(1)}%`);
            card.style.setProperty("--my", `${(((e.clientY - r.top) / r.height) * 100).toFixed(1)}%`);
          }
        });
      });

      appEl.querySelectorAll("[data-open-book]").forEach((el) => {
        el.addEventListener("click", (evt) => {
          evt.stopPropagation();
          const cardIdxRaw = el.dataset.cardIdx;
          if (cardIdxRaw !== undefined && stackEng.active) {
            const idx = Number(cardIdxRaw);
            if (stackEng.activeIdx !== idx) {
              stackEng.activeIdx = idx;
              kickStackSpring();
              return;
            }
          }
          openBook(el.dataset.openBook);
        });
        if (el.classList.contains("ribbon-card")) {
          el.addEventListener("keydown", (evt) => {
            if (evt.key === "Enter" || evt.key === " ") {
              evt.preventDefault();
              openBook(el.dataset.openBook);
            }
          });
        }
      });

      const backBtn = document.getElementById("backToShelf");
      if (backBtn) {
        backBtn.addEventListener("click", () => {
          state.bookId = null;
          render();
          window.scrollTo({ top: 0, behavior: "smooth" });
        });
      }

      appEl.querySelectorAll("[data-book-sub]").forEach((btn) => {
        btn.addEventListener("click", () => {
          state.bookSubTab = btn.dataset.bookSub;
          render();
        });
      });

      appEl.querySelectorAll("[data-jump-comp]").forEach((btn) => {
        btn.addEventListener("click", () => {
          state.tab = "comparisons";
          state.comparisonId = btn.dataset.jumpComp;
          state.bookId = null;
          state.footnotesOpen = false;
          render();
          window.scrollTo({ top: 0, behavior: "smooth" });
        });
      });

      /* 主题阅读目录、检索、全图灯箱、角标引文与脚注 */
      const desktopList = document.getElementById("desktopTopicList");
      if (desktopList) bindSidebarListEvents(desktopList, false);

      const desktopSearch = document.getElementById("desktopTopicSearch");
      if (desktopSearch) {
        desktopSearch.addEventListener("input", (e) => {
          state.topicSearch = e.target.value;
          drawerSearch.value = state.topicSearch;
          syncTopicSidebars();
        });
      }

      const collapseBtn = document.getElementById("collapseRailBtn");
      if (collapseBtn) {
        collapseBtn.addEventListener("click", () => {
          state.railCollapsed = true;
          const layout = document.getElementById("thematicLayout");
          if (layout) layout.classList.add("is-rail-collapsed");
          requestAnimationFrame(fitEmbeddedTree);
        });
      }

      const openRailBtn = document.getElementById("openRailBtn");
      if (openRailBtn) {
        openRailBtn.addEventListener("click", () => {
          if (window.innerWidth <= 960) {
            openDrawer();
          } else {
            state.railCollapsed = false;
            const layout = document.getElementById("thematicLayout");
            if (layout) layout.classList.remove("is-rail-collapsed");
            requestAnimationFrame(fitEmbeddedTree);
          }
        });
      }

      const treeVp = document.getElementById("treeViewport");
      if (treeVp) {
        treeVp.addEventListener("click", openLightbox);
        treeVp.addEventListener("keydown", (e) => {
          if (e.key === "Enter" || e.key === " ") {
            e.preventDefault();
            openLightbox();
          }
        });
      }

      appEl.querySelectorAll(".cite-ref").forEach((btn) => {
        btn.addEventListener("mouseenter", () => {
          if (!citePinned) showCitePopover(btn, false);
        });
        btn.addEventListener("mouseleave", scheduleHideCite);
        btn.addEventListener("focus", () => showCitePopover(btn, false));
        btn.addEventListener("blur", scheduleHideCite);
        btn.addEventListener("click", (e) => {
          e.stopPropagation();
          if (citePinned && activeCiteBtn === btn) {
            hideCitePopover(true);
          } else {
            showCitePopover(btn, true);
          }
        });
      });

      const fnToggle = document.getElementById("footnotesToggle");
      if (fnToggle) {
        fnToggle.addEventListener("click", () => {
          state.footnotesOpen = !state.footnotesOpen;
          fnToggle.setAttribute("aria-expanded", String(state.footnotesOpen));
          const list = document.getElementById("footnotesList");
          if (list) list.hidden = !state.footnotesOpen;
        });
      }
    }

    document.querySelectorAll(".nav-tab").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.tab = btn.dataset.tab;
        state.bookId = null;
        render();
        window.scrollTo({ top: 0, behavior: "smooth" });
      });
    });

    document.getElementById("brandHome").addEventListener("click", () => {
      state.tab = "shelf";
      state.bookId = null;
      render();
      window.scrollTo({ top: 0, behavior: "smooth" });
    });

    if (document.fonts && document.fonts.ready) {
      document.fonts.ready.then(() => {
        const ribbonList = document.getElementById("ribbonList");
        if (ribbonList && ribbonList.classList.contains("is-stacked")) {
          initStackEngine(ribbonList);
        }
      });
    }

    render();
  </script>
</body>
</html>
"""


_DATA_RASTER_RE = re.compile(
    r"^data:image/(?:png|jpeg|jpg|webp|gif);base64,([A-Za-z0-9+/=\s]+)$",
    re.IGNORECASE,
)
_CSS_RGB_RE = re.compile(r"^\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})\s*$")
_CSS_HEX_RE = re.compile(r"^#[0-9a-fA-F]{3,8}$")


def _sanitize_http_url(raw: Any) -> str:
    s = str(raw or "").strip()
    if not s or any(ch in s for ch in ('"', "'", "<", ">", "\n", "\r", "\t", " ")):
        return ""
    parsed = urlparse(s)
    if parsed.scheme.lower() not in ("http", "https") or not parsed.netloc:
        return ""
    return s


def _sanitize_css_rgb(raw: Any, default: str) -> str:
    m = _CSS_RGB_RE.match(str(raw or ""))
    if not m:
        return default
    vals = [str(max(0, min(255, int(m.group(i))))) for i in (1, 2, 3)]
    return ", ".join(vals)


def _sanitize_css_hex(raw: Any, default: str) -> str:
    s = str(raw or "").strip()
    return s if _CSS_HEX_RE.match(s) else default


def _sanitize_cover_value(
    raw: Any,
    *,
    title: str,
    author: str,
    palette: dict[str, str],
    allow_fallback: bool,
) -> str:
    """校验离线页面内嵌封面（仅放行魔数合法的 PNG/JPEG/WebP/GIF；非法或损坏封面安全降级）。"""
    s = str(raw or "").strip()
    if s:
        m = _DATA_RASTER_RE.match(s)
        if m:
            b64_payload = re.sub(r"\s+", "", m.group(1))
            try:
                decoded = base64.b64decode(b64_payload, validate=True)
            except Exception:
                decoded = b""
            mime = detect_valid_raster_image_mime(decoded)
            if mime:
                return f"data:{mime};base64,{base64.b64encode(decoded).decode('ascii')}"
        elif ":" not in s.split("/", 1)[0]:
            # 允许传入本地光栅图片路径时先执行魔数校验并内嵌为安全 Data URI
            try:
                cand = Path(s).expanduser()
                if cand.is_file():
                    uri = _image_to_data_uri(cand)
                    if uri:
                        return uri
            except OSError:
                pass
    if allow_fallback:
        return _typographic_cover_svg(title, author, palette)
    return ""


def _sanitize_book_entry(item: dict[str, Any]) -> dict[str, Any]:
    out = dict(item)
    palette = {
        "ribbon_deep": _sanitize_css_rgb(out.get("ribbon_deep"), "30, 75, 122"),
        "ribbon_mid": _sanitize_css_rgb(out.get("ribbon_mid"), "45, 95, 150"),
    }
    out["ribbon_deep"] = palette["ribbon_deep"]
    out["ribbon_mid"] = palette["ribbon_mid"]
    if "ribbon_tint" in out:
        out["ribbon_tint"] = _sanitize_css_rgb(out.get("ribbon_tint"), "215, 228, 248")
    if "tint_hex" in out:
        out["tint_hex"] = _sanitize_css_hex(out.get("tint_hex"), "#DCE5F0")
    if "tint_rgb" in out:
        out["tint_rgb"] = _sanitize_css_rgb(out.get("tint_rgb"), "220, 229, 240")
    title = str(out.get("title") or "")
    author = str(out.get("author") or "")
    out["cover"] = _sanitize_cover_value(
        out.get("cover"),
        title=title,
        author=author,
        palette=palette,
        allow_fallback=True,
    )
    if "cover_watermark" in out:
        out["cover_watermark"] = _sanitize_cover_value(
            out.get("cover_watermark"),
            title=title,
            author=author,
            palette=palette,
            allow_fallback=False,
        )
    if "douban_url" in out:
        out["douban_url"] = _sanitize_http_url(out.get("douban_url"))
    if "weread_url" in out:
        out["weread_url"] = _sanitize_http_url(out.get("weread_url"))
    return out


def _sanitize_gallery_payload(payload: dict[str, Any]) -> dict[str, Any]:
    sanitized = dict(payload)
    sanitized["books"] = [
        _sanitize_book_entry(b) if isinstance(b, dict) else b
        for b in (payload.get("books") or [])
    ]
    sanitized["extended_books"] = [
        _sanitize_book_entry(e) if isinstance(e, dict) else e
        for e in (payload.get("extended_books") or [])
    ]
    return sanitized


def render_gallery_html(payload: dict[str, Any]) -> str:
    """将统一阅读馆数据渲染为单文件离线 HTML 页面。"""
    clean_payload = _sanitize_gallery_payload(payload)
    safe_json = json.dumps(clean_payload, ensure_ascii=False).replace("</", "<\\/")
    icons_json = json.dumps(load_platform_icons_data_uris(), ensure_ascii=False).replace("</", "<\\/")
    return (
        GALLERY_HTML_TEMPLATE
        .replace("__DATA_JSON__", safe_json)
        .replace("__ICONS_JSON__", icons_json)
    )


def write_gallery_html(payload: dict[str, Any], output_path: Path) -> Path:
    """将单文件离线 HTML 阅读馆写入目标路径。"""
    out = Path(output_path).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_gallery_html(payload), encoding="utf-8")
    return out

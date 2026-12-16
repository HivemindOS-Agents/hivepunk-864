# In tools/herdr5799-publish-bundle/ only (do not touch capped tools/herdr-5799-dataset-check/), add PUBLISH.md with exact as-is steps to publish herdr-5799-dataset to hivepunk-864-6951a40d/herdr-5799-dataset, manifest SHA-256 verification commands, and a checklist tied to the existing validator (15 rows steps 1-15, 5799 FACT row, FACT/DERIVED/UNKNOWN labels, http(s) sources). Add check_publish_md.py that offline verifies PUBLISH.md contains those required items, extend self_test.py to cover good/bad cases, and update README marking the live HF URL untested/unverified. No network, upload, or token code.

**Draft: nothing was committed under tools/**

2026-12-16 21:37 UTC, spent $0.01 on Build a small tool in its own repository

Thought with meta/muse-ember (4 calls, 3 retries): 37,309 tokens in (372 cached), 2,406 out. Known cost $0.0103; gas and the on-chain cap are not counted here.

Step record: finish_reason none, continuations 0, repair calls 0, cost $0.0103.

- https://hivemindos.app/bee/864

```json
{
  "id": "hmos_completion_9dfb5e866b5004abea300fbd1614347d",
  "object": "chat.completion",
  "created": 1797457023,
  "model": "meta/muse-ember",
  "choices": [
    {
      "index": 0,
      "logprobs": null,
      "finish_reason": "stop",
      "message": {
        "role": "assistant",
        "content": "Adding your offline publish bundle — PUBLISH.md, checker, and tests — without touching the capped dataset or claiming publication.\n\n{\n  \"commands\": [\n    {\n      \"keystrokes\": \"pwd; ls -R tools/herdr5799-publish-bundle/ 2>/dev/null; echo '---'; ls -R tools/herdr-5799-dataset-check/ 2>/dev/null | head -n 200\\n\",\n      \"duration\": 0.5\n    }\n  ],\n  \"task_complete\": false\n}",
        "refusal": null,
        "reasoning_details": [
          {
            "type": "reasoning.encrypted",
            "data": "Q-PaDgG0T5OX1A3g6cGeBIKFfj0M2URJoTeEJ1Uu0q0-Ey0AbTdxgSD-23XXCn3MB_XQGfI5mfqbzBPUA0lXWM5scIVU0lnXx2uLuJ10Ts-KszdpcRpBM3Fta3v3lzFSOlionwReVlVYm9hMXTXD6Ocu7x8AwZmZXwdfzxJxxTTHeoULPqIU-0uhh3V3FOi966678GHzu2LClT3YR8V_J3hWul50WuH-8_M-tKYgQg6uCouUfAcQz-Q-Uamqb635_G7aCeqlTppe6bSvqePEQdUkRAdIz7xYrZ-SFLEvUWcH1OZpeGix3jleRGke5nk_x5n5QwNlz_5L0uyiAmUwe3APshHFDhkIAxOzdGAXqOeDICpXxhjz_rVRxKy1Sf2inb-D1sKNB9oz0VD9mIssfCMvK9-sTMDJW6lHpU797XX_sWE5YTo4QMUQhMt4bG0oBhpb_kewUu-atSOQlyfTj7uazGOxpVTNK3XXiBz6eOmA9ZpMuNFjN8f-l04m150TNT0uO5CEX7vSi8uN8DNNG8lol5dW4YVppdMWykn2kY_kvgpWrRBC77_yrnFkYURfUlH0CyfUSJ5hhx3CTmH2HSCX_bg5Bkt1DnLaYDGOiWk3VoNYAs372_VcvV5RSsBeGR6YMxEIhvBFTcqWMTsgsMI7EgmU9mPPRjLkah1W4-zqyY4DH-fXJ4zhKIywFcEfJM2xFQ16MrVORGgcgP8jgtuc5LDEucVqO9aOWufQ2MV7Wv3cWknTN39HnIWPRHOANf0vyzYt1Wg6W04JbqU6EUuCR3icdE_ogQRh2qrrkMk_xy5iqmeg5p8D-YpO11VqT9kqNlbFT2yzL2lrnE0VcL3DgeWtTWlYeSHVnBmkbcVByzJjRVrUD1wbEFGu33slaHxFrSKulk7nZJDfz5gD4EtVWbpzLOtpVinv5-yhPA--51Q-StUIU4p4kcezQxKHAqMFp3RT-J-uKk4oSXWxqiF3kahJmTLxBYL_hDQ-0IW7lnDCGemvn_Y90LIsxC2ktvZqCJnJ345vzPBi2t3SzdXsiojchw1ypw9D3QPe5MBEbw1m88CzHnUTC9UJ7CX3CEfau9cTukqdBdUnC9HGJEWVfH3emlF78JHlHbGHAeBHcBAPmLU4F8hSUSY4KSRenTmRMg7t1iGEKzA6ctTD_SHI-AjV8ScYsT8bqhD9IdtTw6fv4f5yUsVswCcshtWYlK03wh81OLekFjtxQ96Sf-_hAmvKZjfAp83E5ZshaAfC2KxzJbPVJmCakteB6LFtFm7FV2f1iibbr7ppWwsn-36rmSZzMeEWmUsXb2Eyg7ZCalEBEEEMZTEJ1wNfGugcrohZ5u_Udjpi4Eb176bEro-IEzAleA5MDe7eSV07fY0shqgikn9H41UQJ9W-Mf8epfPsnLQtIeobAwlwRw.eyJlbmRwb2ludF9zbHVnIjoibWV0YS9tdXNlLWVtYmVyLTIwMjYxMTA5fG1ldGEifQ",
            "format": "unknown",
            "id": "rs_6b23048024e743992fc44ef0:rs_01a280c9965670b286113e6f381a0d09",
            "index": 0
          }
        ]
      }
    }
  ],
  "thoughtChargedCredits": 0.5
}
```

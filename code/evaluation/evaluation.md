# Partial evaluation report - NOT A FULL EVALUATION

Prepared: 2026-12-13T17:04:04+05:30

Run status: **INCOMPLETE**. This report covers the observed status of all 500 requests, with automated structural checks for the 248 available prediction rows. It is not a full challenge evaluation and does not establish prediction quality or perfect correctness.

## Outcome counts

- Successful prediction rows: 248 (all output rows passed the offline structural validator and matched their active checkpoints and scored traces).
- Failed: 188 (includes 32 deterministic-fallback results; none are included as predictions).
- Quarantined: 11.
- Skipped/deferred: 53.
- Missing predictions: 252.
- Full-run completion: no.

## Automated checks on the 248 available rows

- Exact official eight-column header and order: PASS.
- 248 unique case IDs, exactly matching the run status successful ID set: PASS.
- JSON cells: valid compact single-line arrays of objects: PASS.
- Runner output, allocation, budget, metric status, and constraint validator (`validate_rows`): PASS for all 248 rows.
- Exact string-cell equality against latest successful checkpoint: PASS for all 248 rows.
- Scored trace present and matches active checkpoint: PASS for all 248 rows.
- Captured evidence reference lookup: 0 unmatched references among the 248 rows.
- Captured evidence `as_of` publication-date scan: 0 future-dated records among the 248 rows.
- Human judgment of evidence relevance, business fit, creative quality, and allocation optimality: NOT COMPLETED.

## Per-request verdicts

"Structural checks pass" means only that the available row conforms to the checked schema and captured constraints. It is not a claim that the recommendation is substantively optimal. Missing rows are explicitly marked not scored.

| case_id | status | verdict / reason |
|---|---|---|
| `case_36` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_37` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_38` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_41` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_43` | FAILED / NOT SCORED | Explicit deterministic fallback is retained in failure history and excluded from predictions. |
| `case_44` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_46` | QUARANTINED / NOT SCORED | Existing checkpoint failed validation and was quarantined; no prediction row. |
| `case_47` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_48` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_49` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_50` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_52` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_54` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_55` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_57` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_58` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_59` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_60` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_61` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_62` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_63` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_64` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_65` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_67` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_68` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_70` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_71` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_72` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_73` | QUARANTINED / NOT SCORED | Invalid output was quarantined; no prediction row. |
| `case_74` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_75` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_76` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_77` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_78` | FAILED / NOT SCORED | Explicit deterministic fallback is retained in failure history and excluded from predictions. |
| `case_80` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_81` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_82` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_83` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_85` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_86` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_87` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_88` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_89` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_90` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_91` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_93` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_94` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_99` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_100` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_101` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_102` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_103` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_106` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_107` | FAILED / NOT SCORED | Explicit deterministic fallback is retained in failure history and excluded from predictions. |
| `case_109` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_111` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_112` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_113` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_114` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_115` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_116` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_117` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_118` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_119` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_121` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_122` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_123` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_124` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_126` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_127` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_128` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_129` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_131` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_132` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_133` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_134` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_135` | QUARANTINED / NOT SCORED | Invalid output was quarantined; no prediction row. |
| `case_138` | FAILED / NOT SCORED | Explicit deterministic fallback is retained in failure history and excluded from predictions. |
| `case_139` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_140` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_141` | FAILED / NOT SCORED | Explicit deterministic fallback is retained in failure history and excluded from predictions. |
| `case_142` | QUARANTINED / NOT SCORED | Invalid output was quarantined; no prediction row. |
| `case_143` | QUARANTINED / NOT SCORED | Invalid output was quarantined; no prediction row. |
| `case_145` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_147` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_148` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_149` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_150` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_151` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_152` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_153` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_155` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_156` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_157` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_158` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_160` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_161` | FAILED / NOT SCORED | Explicit deterministic fallback is retained in failure history and excluded from predictions. |
| `case_162` | FAILED / NOT SCORED | Explicit deterministic fallback is retained in failure history and excluded from predictions. |
| `case_164` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_165` | FAILED / NOT SCORED | Explicit deterministic fallback is retained in failure history and excluded from predictions. |
| `case_166` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_168` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_169` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_170` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_171` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_172` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_173` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_175` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_176` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_177` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_178` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_179` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_180` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_182` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_183` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_184` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_188` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_189` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_190` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_191` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_192` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_193` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_195` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_196` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_197` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_198` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_199` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_200` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_201` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_202` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_205` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_207` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_208` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_209` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_210` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_211` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_212` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_213` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_214` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_215` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_216` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_217` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_218` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_219` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_221` | FAILED / NOT SCORED | Explicit deterministic fallback is retained in failure history and excluded from predictions. |
| `case_222` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_224` | QUARANTINED / NOT SCORED | Invalid output was quarantined; no prediction row. |
| `case_225` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_226` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_227` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_228` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_229` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_231` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_232` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_233` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_234` | FAILED / NOT SCORED | Explicit deterministic fallback is retained in failure history and excluded from predictions. |
| `case_235` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_236` | QUARANTINED / NOT SCORED | Invalid output was quarantined; no prediction row. |
| `case_237` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_238` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_240` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_241` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_242` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_243` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_244` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_245` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_246` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_247` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_249` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_250` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_251` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_253` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_254` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_255` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_256` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_257` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_258` | FAILED / NOT SCORED | Explicit deterministic fallback is retained in failure history and excluded from predictions. |
| `case_260` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_261` | FAILED / NOT SCORED | Explicit deterministic fallback is retained in failure history and excluded from predictions. |
| `case_263` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_264` | FAILED / NOT SCORED | Explicit deterministic fallback is retained in failure history and excluded from predictions. |
| `case_265` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_266` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_267` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_268` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_270` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_272` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_273` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_274` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_275` | FAILED / NOT SCORED | Explicit deterministic fallback is retained in failure history and excluded from predictions. |
| `case_276` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_277` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_281` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_282` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_283` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_285` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_287` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_288` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_289` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_290` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_291` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_293` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_294` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_295` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_296` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_297` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_298` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_299` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_300` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_302` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_303` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_304` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_305` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_306` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_307` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_308` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_309` | FAILED / NOT SCORED | Explicit deterministic fallback is retained in failure history and excluded from predictions. |
| `case_311` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_312` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_313` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_314` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_315` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_316` | FAILED / NOT SCORED | Explicit deterministic fallback is retained in failure history and excluded from predictions. |
| `case_317` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_318` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_319` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_320` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_322` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_323` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_325` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_326` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_327` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_328` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_329` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_330` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_331` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_332` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_333` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_334` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_335` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_336` | QUARANTINED / NOT SCORED | Invalid output was quarantined; no prediction row. |
| `case_337` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_339` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_340` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_342` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_343` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_346` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_347` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_348` | FAILED / NOT SCORED | Explicit deterministic fallback is retained in failure history and excluded from predictions. |
| `case_349` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_350` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_351` | FAILED / NOT SCORED | Explicit deterministic fallback is retained in failure history and excluded from predictions. |
| `case_352` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_353` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_354` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_355` | FAILED / NOT SCORED | Explicit deterministic fallback is retained in failure history and excluded from predictions. |
| `case_358` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_359` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_360` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_361` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_362` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_364` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_365` | FAILED / NOT SCORED | Explicit deterministic fallback is retained in failure history and excluded from predictions. |
| `case_366` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_367` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_370` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_371` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_372` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_374` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_375` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_376` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_377` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_378` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_379` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_380` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_382` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_383` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_384` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_385` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_386` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_387` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_388` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_389` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_390` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_391` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_392` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_393` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_394` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_395` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_396` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_397` | FAILED / NOT SCORED | Explicit deterministic fallback is retained in failure history and excluded from predictions. |
| `case_398` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_399` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_400` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_401` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_402` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_404` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_406` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_407` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_408` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_409` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_411` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_412` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_413` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_414` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_415` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_416` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_417` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_418` | FAILED / NOT SCORED | Explicit deterministic fallback is retained in failure history and excluded from predictions. |
| `case_419` | FAILED / NOT SCORED | Explicit deterministic fallback is retained in failure history and excluded from predictions. |
| `case_421` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_422` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_423` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_424` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_425` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_426` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_427` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_429` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_430` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_431` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_432` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_433` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_434` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_435` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_436` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_437` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_438` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_440` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_441` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_442` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_443` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_444` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_446` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_447` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_448` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_449` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_450` | QUARANTINED / NOT SCORED | Invalid output was quarantined; no prediction row. |
| `case_451` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_452` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_453` | FAILED / NOT SCORED | Explicit deterministic fallback is retained in failure history and excluded from predictions. |
| `case_454` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_455` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_456` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_457` | FAILED / NOT SCORED | Explicit deterministic fallback is retained in failure history and excluded from predictions. |
| `case_458` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_459` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_460` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_461` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_462` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_463` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_464` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_465` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_466` | FAILED / NOT SCORED | Explicit deterministic fallback is retained in failure history and excluded from predictions. |
| `case_467` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_468` | FAILED / NOT SCORED | Explicit deterministic fallback is retained in failure history and excluded from predictions. |
| `case_469` | FAILED / NOT SCORED | Explicit deterministic fallback is retained in failure history and excluded from predictions. |
| `case_470` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_471` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_472` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_473` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_474` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_477` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_479` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_480` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_481` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_482` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_483` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_484` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_485` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_486` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_487` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_488` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_490` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_491` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_492` | FAILED / NOT SCORED | Explicit deterministic fallback is retained in failure history and excluded from predictions. |
| `case_494` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_495` | FAILED / NOT SCORED | Explicit deterministic fallback is retained in failure history and excluded from predictions. |
| `case_497` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_498` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_499` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_500` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_501` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_502` | QUARANTINED / NOT SCORED | Invalid output was quarantined; no prediction row. |
| `case_503` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_505` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_507` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_510` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_512` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_513` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_514` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_515` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_516` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_517` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_518` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_519` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_520` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_521` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_522` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_523` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_525` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_526` | FAILED / NOT SCORED | Explicit deterministic fallback is retained in failure history and excluded from predictions. |
| `case_528` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_529` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_531` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_532` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_533` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_534` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_535` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_536` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_537` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_538` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_539` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_541` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_542` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_543` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_544` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_545` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_546` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_547` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_548` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_550` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_551` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_552` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_553` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_554` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_555` | FAILED / NOT SCORED | Explicit deterministic fallback is retained in failure history and excluded from predictions. |
| `case_556` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_557` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_559` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_561` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_562` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_565` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_567` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_568` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_569` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_570` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_571` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_572` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_573` | QUARANTINED / NOT SCORED | Invalid output was quarantined; no prediction row. |
| `case_574` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_575` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_576` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_577` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_578` | SUCCESSFUL PREDICTION | AUTOMATED STRUCTURAL CHECKS PASS - substantive/human review remains open. |
| `case_579` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_580` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_581` | FAILED / NOT SCORED | No prediction row; Gemini request failure (RESOURCE_EXHAUSTED). |
| `case_582` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_584` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_585` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_586` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_587` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_588` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_589` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_590` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_591` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_592` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_593` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_595` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_596` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_597` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_598` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_599` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_600` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_601` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_602` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_603` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_604` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_605` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_606` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_607` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_608` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_609` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_610` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_611` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_612` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_613` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_614` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_617` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_618` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_619` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_620` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_621` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_622` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_624` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_625` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_626` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_627` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_628` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_629` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_631` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_632` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_634` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_635` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_638` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_639` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_640` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_641` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_642` | SKIPPED / DEFERRED | No prediction was generated for this request. |
| `case_643` | SKIPPED / DEFERRED | No prediction was generated for this request. |

No verdict in this report turns a failed, quarantined, or skipped request into a prediction. The missing 252 requests remain unresolved.

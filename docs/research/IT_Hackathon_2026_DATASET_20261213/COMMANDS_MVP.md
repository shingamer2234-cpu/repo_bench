# Lệnh thực thi và các mốc kiểm MVP

Ngày thực hiện: 13/12/2026 giờ Việt Nam. Không chạy Python test/build/solver/rejudge trên laptop. Các thao tác local là đọc/soạn file, Git/GitHub API, JSON metadata, hash, sao chép/đóng gói và thu/giải mã artifact. Key không ghi vào tài liệu hoặc Git.

## Lệnh CI đã thực thi

Các lệnh dưới đây chạy **trên Actions**; đường dẫn theo working directory của workflow.

```bash
python -m pip install numpy==2.3.5 shapely==2.1.2 psutil==7.2.2 pytest==9.1.1 coverage==7.15.2 scipy==1.16.3 svgpathtools==1.7.1
# Pilot còn cài spyrrow==0.10.0; audit cuối cài ruff==0.14.9.
ruff check --select E9,F63,F7,F82 mvp/*.py

cd mvp
python -m coverage run --source=gates,build_dataset,audit_bench,upstream_curves,supplement_witnesses -m pytest -q test_*.py --junitxml=../reports/final-tests.xml
MVP_VINH_ARCHIVE_PATH=../_private/vinh_inputs.zip python -m coverage run --append --source=gates,build_dataset,audit_bench,upstream_curves,supplement_witnesses build_dataset.py --out ../rebuilt
python -m coverage run --append --source=gates,build_dataset,audit_bench,upstream_curves,supplement_witnesses supplement_witnesses.py --data ../rebuilt --archive ../_private/vinh_inputs.zip
python -m coverage run --append --source=gates,build_dataset,audit_bench,upstream_curves,supplement_witnesses audit_bench.py --data ../rebuilt --plan BENCH_PLAN.json --raw ../raw --out ../final
python -m coverage report --fail-under=80
python -m coverage json
```

Pilot dùng đúng lệnh sau, mỗi block theo BENCH_PLAN.json:

```bash
python -u mvp/mvp_bench.py --data output --plan mvp/BENCH_PLAN.json --block BLOCK --out bench
```

Wrapper gọi nguyên bản run_process/scored_verdict ở lib/m_check/benchmark_fair.py. Current gọi final_tuned.py với budget 120, root seed và rot-mode mrr180; Vinh gọi solve_layout.py --timed. Không sửa source/harness/checker để đạt điểm.

## Điều khiển Actions từ local

```powershell
gh repo view OWNER/geo-sweeps --json nameWithOwner,isPrivate,defaultBranchRef
gh auth status
gh api repos/OWNER/geo-sweeps
gh api repos/OWNER/geo-sweeps/actions/workflows
gh api repos/OWNER/geo-sweeps/actions/runs/RUN_ID/jobs --paginate

gh workflow run mvp-data.yml -R OWNER/geo-sweeps -f phase=qualify
gh workflow run mvp-data.yml -R OWNER/geo-sweeps -f phase=build
gh workflow run mvp-data.yml -R lenamkhanhh/geo-sweeps -f phase=freeze
gh workflow run mvp-pilot.yml -R OWNER/geo-sweeps -f 'blocks=[...]'
gh workflow run mvp-final-audit.yml -R lenamkhanhh/geo-sweeps -f transport=api
gh workflow run mvp-qa.yml -R wibulord2k7/geo-sweeps

gh run list -R OWNER/geo-sweeps --workflow WORKFLOW --limit 1 --json databaseId,status,url
gh run view RUN_ID -R OWNER/geo-sweeps --json status,conclusion,jobs
gh run view RUN_ID -R OWNER/geo-sweeps --log
gh run view RUN_ID -R OWNER/geo-sweeps --log-failed
gh run download RUN_ID -R OWNER/geo-sweeps -D DESTINATION
gh run download RUN_ID -R OWNER/geo-sweeps -n pilot-block-BLOCK -D DESTINATION
```

OWNER là lenamkhanhh, KenGieth hoặc wibulord2k7. Ba lịch pilot cố định là các block có block%3 lần lượt 0/1/2. Tổng 40 block, không resample khi có kết quả.

Các API nguồn đã dùng: commit/tree/contents của miqua2308/ITHackathon, VinhTg/xep-rap-song-song và fittedgenes/GarmentCode-Nesting; chỉ lấy metadata, BTC/Vinh snapshot được phép và đúng 98 JSON canary FittedGenes cùng hai file curve source. Git blob của Vinh source/algorithms được đối chiếu bằng git hash-object. Không tải bulk 3.450 pattern, mesh hoặc pipeline 3D.

## Git và file I/O local

- git clone --depth 1 cho ba repo vào _execution/actions-main, actions-ken, actions-third.
- git remote -v, status --short với path scope, fetch, log, diff --stat và diff theo mvp/.github/workflows để kiểm thay đổi.
- git add chỉ các file MVP/workflow, commit và push origin main phục vụ Actions; pull --no-rebase --no-edit hoặc merge origin/main để giữ thay đổi confirm/PLAN_FULL1000 của công việc khác. Không force-push.
- git hash-object dùng đối chiếu Vinh code tại commit pin; git rev-parse --absolute-git-dir dùng lưu backup artifact key ngoài working tree.
- rg --files/rg -n giới hạn các folder nghiên cứu liên quan; Get-Content, Get-ChildItem, Get-FileHash, Get-Command, Test-Path, Resolve-Path và các phép đọc JSON/nhóm metadata.
- Copy-Item/New-Item, Set-Content và IO.File.WriteAllText để stage file/config/workflow; source edits dùng apply_patch.
- IO.Compression.ZipFile.OpenRead + StreamReader chỉ đọc cấu trúc preview để xác định source witness; không chạy phép kiểm hình học local.
- Invoke-WebRequest tải archive private qua URL có quyền; URL không lưu vào source/report.
- tar -cf/-xzf/-czf và openssl enc -aes-256-cbc -pbkdf2 -iter 200000 với password từ environment để chuyển working data/artifact; không in key.
- gh secret set MVP_ARTIFACT_KEY bằng stdin trên ba repo; MVP_VINH_ARCHIVE_URL là secret tạm đã xóa sau khi chuyển sang encrypted source bundle.
- Remove-Item chỉ xóa environment variable của bước giải mã và bản key local trong working tree sau khi đã sao chép/đối chiếu bản trong metadata Git. Không xóa source/data/branch của người khác.

Repo private PackingSolver chỉ kiểm status/path/hash, chưa stage/commit/push bộ thay đổi này.

## Mốc RED/GREEN và lỗi hạ tầng

| Run | Mục đích / kết quả |
|---|---|
| 49011829898 | RED: 28 test thực thi, thiếu implementation gate |
| 49012402356 | RED: builder chưa triển khai; property fixture còn NumPy scalar |
| 49013158211 | 31 test GREEN, gate coverage 91%; build dừng ở private Vinh URL |
| 49013463103 /49013468386 | Authenticated transport thử nghiệm; thứ hai lỗi URL tạm, đã thay bằng encrypted source |
| 49014093449 /49014154366 /49014243905 | RED cho archive classification, pilot schedule và frame curve không thẳng trục |
| 49014529794 | Adapter integration lỗi scalar/list complex, đã sửa |
| 49014652544 /49014759585 | Build đúng curve: 35 test, 96% gate coverage; hai build khớp 1.551 file |
| 49014995689 | Freeze source/protocol trước pilot |
| 49015185116 /49015190254 /49015195877 | Pilot main/KenGieth/third: 40 block, 208 task, hoàn tất tất cả |
| 49015694037 | Dispatch nhầm head trước merge, đã hủy; không dùng làm bằng chứng |
| 49015763084 /49016291402 /49016458241 /49016868255 | RED cho frozen-selection guard/report completeness/bootstrap; có một QA bổ sung trên macOS, không dùng để benchmark |
| 49018192963 | 43 test GREEN; registry 199 và frozen selection rebuild giữ hash |
| 49019214233 | Audit E2E đầu: 208/208 accepted, 95% core coverage |
| 49019712912 | RED cho witness addendum và giữ nguyên manifest |
| 49020057625 | 46 test GREEN, chứng nhận 506/510; bốn dense rotation còn RIGID |
| 49021193669 | RED cho bounded pose hint và idempotence metadata |
| **49021530188** | **Audit nghiệm thu: 48 test GREEN, static checks qua, 95% core coverage, 510/510 FEASIBLE, 208/208 pilot rejudged/accepted** |
| 49023671832 /49023686697 | Qualification sau đồng bộ trên KenGieth/third: mỗi repo 48 test GREEN |
| **49024160034** | **Workflow build mặc định GREEN: 48 test trước build, 510/510 certified, canary 91/7, frozen manifest giữ nguyên** |

Các build 70 PASS canary trước khi sửa frame curve chỉ là checkpoint bị supersede; bản nghiệm thu là 91 PASS/7 UNSUPPORTED. Không lấy checkpoint lỗi làm kết quả cuối, không chạy lại riêng lượt điểm xấu. Các lượt audit lặp kiểm lại raw outputs, không chạy lại solver.

Gói dataset-only từ run 49024160034 được tải, giải mã để đối chiếu hai manifest, rồi cùng một ciphertext được lưu vào mvp/dataset-v1.tar.enc của cả ba repo. SHA256 ciphertext: 55f2c8b67f397a740f0f01cb51b75f04b85cd4006aadacf6f014ca41eb499895. Không thay mvp/BENCH_PLAN.json đã đăng ký pilot. Commit đồng bộ cuối: main b57373f, KenGieth 5018008, third 5eb3429. Đây là cập nhật gói dữ liệu đã kiểm, không chạy lại solver hoặc đổi lịch benchmark.

Kiểm thu local chỉ dùng metadata/file I/O: đọc SHA256SUMS.json và Get-FileHash đối chiếu 1.713 file, không sai khác; 14 source/config file ×ba repo =42 đối chiếu, không drift; thu đủ 208 row.json; regex kiểm relative links của bốn tài liệu chính, không link hỏng; rg -l rà token literal, không thấy match. Checker hash giữ nguyên; bản key cũ trong working tree đã vắng mặt. Các bước này không chạy Python, solver hay hình học trên máy local. Scoped git status của repo private chỉ có folder MVP chưa track, chưa stage/commit/push.

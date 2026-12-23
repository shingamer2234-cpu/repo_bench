# Nguồn và attribution

- [PackingSolver](https://github.com/fontanf/packingsolver), Florian Fontan và contributors: native binary chính thức, nguồn pinned tại commit `b8653b9db56aaf2193118f9ca7dedf0b52f0399c`. Giữ [LICENSE MIT](solver/PS_WARM/LICENSE-packingsolver); mã nguồn upstream giữ nguyên byte, bản Linux x86-64 portable (`rebuilt_irregular`, `warm_runner`) được build trong `quay.io/pypa/manylinux_2_28_x86_64` với `-static-libstdc++ -static-libgcc` (yêu cầu tối đa `GLIBC_2.25`), xem [BUILD.md](solver/parity_i1/bin/BUILD.md). Hash bản gốc lịch sử ở [runtime proof](results/cleanup/runtime_source_proof.json); manifest/build lịch sử phục hồi theo [cleanup log](docs/CLEANUP_LOG.md).
- [ITHackathon](https://github.com/miqua2308/ITHackathon): nguồn public train data và demo đã thu thập trong research ban đầu; giữ các README/notice của nguồn.
- [spyrrow](https://github.com/PaulDL-RS/spyrrow), [Sparrow](https://github.com/JeroenGar/sparrow), [jagua-rs](https://github.com/JeroenGar/jagua-rs):
  - Binary Linux x86-64 mặc định mới `solver/parity_i1/bin/sparrow_i1` được build dạng musl `static-pie` (không phụ thuộc thư viện động `NEEDED`) từ [Sparrow](https://github.com/JeroenGar/sparrow) (MIT, commit pinned `6186a79ecc33ba74a4b559b74eb68910c830e073`, sử dụng [jagua-rs](https://github.com/JeroenGar/jagua-rs) MPL-2.0 khóa qua `solver/parity_i1/bin/Cargo.lock`), áp dụng 3 patch tự viết của team (`combined.patch`, `tune_patch.py`, `parity_c4_patch.py` — lưu kèm trong `solver/parity_i1/bin/`, hướng dẫn tái lập tại [BUILD.md](solver/parity_i1/bin/BUILD.md)).
  - Giấy phép gốc đi kèm: [LICENSE-sparrow (MIT)](solver/parity_i1/bin/LICENSE-sparrow) và [LICENSE-jagua-rs (MPL-2.0)](solver/parity_i1/bin/LICENSE-jagua-rs).
  - SHA256 (`solver/parity_i1/bin/SHA256SUMS`): `f7cfebb1668366abbaf4b2650261445e07d7ca65adefe37a899375e9101688d7  sparrow_i1`.
  - Bản mặc định cũ dùng PackingSolver native vẫn được giữ nguyên tại `solver/solve_legacy.py`. Dependency Python được cài bằng package manager theo lock.
- NumPy, Shapely/GEOS, psutil, pytest, coverage: giấy phép đi kèm các package và dependency của chúng. LICENSE MIT của PackingSolver không được suy thành giấy phép của mọi dependency hoặc mọi tài liệu thu thập.

Các PDF/trang nguồn và dữ liệu được giữ để nghiên cứu, đối chiếu provenance trong repo private. Không tuyên bố sở hữu tài liệu của bên thứ ba.

Đợt PS_WARM có hai Linux binary dựng từ cùng commit upstream `b8653b9db56aaf2193118f9ca7dedf0b52f0399c`:
`rebuilt_irregular` (`f92b744b7a6ca4dd0574fc410ff025d911ba0e7c68003b36205709f34b33e0f4`) và
`warm_runner` (`cbdde1da43b46bec5591a72a09fda885ae1695722fe63c19190b5367861b8f5c`) trong `solver/PS_WARM/bin/`
(build portable `manylinux_2_28_x86_64`, chi tiết tại [BUILD.md](solver/parity_i1/bin/BUILD.md)).
Runner project gọi API local_search upstream; cold/warm cùng thư viện.
Binary Windows/checker cũ giữ nguyên. Giấy phép engine và từng dependency vẫn
thuộc nguồn tương ứng, không coi toàn bộ bundle là một sản phẩm MIT duy nhất.

Research PS_NEXT lưu docs/requirements/LICENSE của
[alehuger/rl_nester](https://github.com/alehuger/rl_nester) tại commit
`fe29036dfbb6b0d693fa4fb97358baad25e48a8a`; license MIT gốc được giữ trong
docs/research/licenses/rl_nester_LICENSE. Đây là tài liệu đánh giá khả năng tích hợp, không
phải một backend đã chạy của project; weights/CGAL wheel chưa xác minh.

## HYBRID V1 dùng trong báo cáo BOLT

- Gói [experiments/hybrid_v1/frozen](experiments/hybrid_v1/frozen/) giữ nguyên byte của lượt full5010. Hash trong gói có quyền ưu tiên khi tái hiện lượt này. Binary và wheel này khác bản mặc định lịch sử ở solver/.
- Nhánh ô lấy từ [VinhTg/xep-rap-song-song](https://github.com/VinhTg/xep-rap-song-song/tree/0f81bc0096111d0531f29837fe08d41b0bab1d4f), commit 0f81bc0096111d0531f29837fe08d41b0bab1d4f, thành viên team. Giữ mã và chú thích trong frozen/vinh. Nguồn không kèm LICENSE riêng trong bản đã thu thập. Repo này tiếp tục private, chưa gán lại giấy phép cho mã của Vinh.
- Binary Rust nhánh chính dùng Sparrow pinned 6186a79ecc33ba74a4b559b74eb68910c830e073 và các patch cũ, thêm [U.diff](experiments/hybrid_v1/build/rust/U.diff). MIT và MPL-2.0 của upstream giữ trong frozen/solver/parity_i1/bin. Các patch S/H/T là tài liệu nghiên cứu trước khi chọn U.
- Wheel spyrrow của nhánh ô giữ nguyên bản đã đo. [Script build và patch](experiments/hybrid_v1/build/scripts/) xác định upstream và thay đổi. Giấy phép của extension và dependency được giữ trong wheel và các nguồn upstream, không áp giấy phép MIT của PackingSolver cho toàn gói.
- Không đưa code, binary hoặc patch của minhkoytech hay dpvinh vào phần bổ sung này. Chỉ có số liệu đối chiếu trong báo cáo riêng tư.

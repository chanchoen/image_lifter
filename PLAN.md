# image_lifter + phase_engine — 아키텍처 & 구현 계획

## 프로젝트 개요

이미지/동영상을 입력받아 VGGT 모델을 통해 3D 데이터로 변환하는 시스템.
두 개의 독립 프로젝트로 구성:

| 프로젝트 | 역할 | 언어/스택 |
|---|---|---|
| **image_lifter** | AI 알고리즘 레이어 (gRPC 서버) | Python + PyTorch |
| **phase_engine** | UI/UX 데스크탑 앱 | Tauri + Rust + React/TypeScript |

---

## 전체 시스템 흐름

```
사용자 (동영상/이미지)
        ↓
phase_engine (Tauri + React)
  - 파일 선택 UI
  - 3D 뷰어 (Three.js point cloud)
  - 진행 상태 표시
        ↓  gRPC (tonic client → grpcio server)
image_lifter (Python gRPC 서버)
  - 프레임 추출 (OpenCV)
  - VGGT 추론
  - 결과 직렬화
        ↓
VGGT 출력물
  ├── Camera Poses (.npy / 4×4 matrices)
  ├── Depth Maps   (.npy per frame)
  └── Point Cloud  (.ply — colored, aggregated)
```

---

## image_lifter — 상세 아키텍처

### 레이어 구조 (Hexagonal / Ports & Adapters)

```
image_lifter/
├── domain/
│   ├── value_objects/
│   │   ├── rgb_frame.py          # 단일 입력 프레임
│   │   ├── depth_map.py          # HxW float32 depth
│   │   ├── camera_pose.py        # 4×4 extrinsic matrix
│   │   ├── camera_intrinsics.py  # fx, fy, cx, cy
│   │   └── point_cloud.py        # N×6 (xyz + rgb)
│   └── aggregates/
│       └── reconstruction_result.py  # poses + depths + cloud
│
├── application/
│   ├── ports/
│   │   ├── input/
│   │   │   └── i_lift_images_input_port.py
│   │   └── output/
│   │       ├── i_geometry_model.py    # VGGT 추상
│   │       └── i_result_exporter.py   # PLY/npy 내보내기
│   ├── use_cases/
│   │   └── lift_images_use_case.py
│   └── dto/
│       ├── lift_request_dto.py        # 입력: 이미지 경로 목록, 설정
│       └── lift_result_dto.py         # 출력: 결과 경로들
│
├── infrastructure/
│   ├── adapters/
│   │   ├── primary/
│   │   │   └── grpc_controller.py     # gRPC servicer
│   │   └── secondary/
│   │       ├── vggt_adapter.py        # IGeometryModel 구현
│   │       ├── ply_exporter.py        # IResultExporter 구현
│   │       └── video_frame_extractor.py  # OpenCV 프레임 추출
│   └── grpc/
│       ├── image_lifter.proto
│       ├── image_lifter_pb2.py        # 자동 생성
│       └── image_lifter_pb2_grpc.py   # 자동 생성
│
└── apps/
    ├── config.py        # 환경변수 기반 설정 (AppConfig)
    ├── di_container.py  # 의존성 주입 (cached_property 패턴)
    └── main.py          # gRPC 서버 시작점
```

### gRPC 프로토콜 설계

```protobuf
service ImageLifter {
  rpc LiftImages(LiftRequest) returns (stream LiftProgress);
}

message LiftRequest {
  repeated string image_paths = 1;
  string output_dir = 2;
  optional float image_size = 3;  // default: 518
}

message LiftProgress {
  oneof payload {
    ProgressUpdate progress = 1;
    LiftResult result = 2;
    ErrorInfo error = 3;
  }
}

message LiftResult {
  string point_cloud_path = 1;         // .ply
  repeated string depth_map_paths = 2; // per-frame .npy
  repeated CameraPose camera_poses = 3;
}
```

---

## phase_engine — 상세 아키텍처

> p_engine과 동일한 구조, 동일한 역할, 새로운 디자인 (PhaseVision 브랜드)

```
phase_engine/
├── rust/
│   ├── Cargo.toml
│   ├── core/              # Rust 핵심 로직
│   │   └── src/
│   │       ├── lib.rs
│   │       └── lifter_client.rs   # tonic gRPC → image_lifter
│   ├── ffi/               # C API (p_engine_cpp 패턴 동일)
│   │   └── src/
│   └── tauri_app/
│       ├── src-tauri/     # Tauri 백엔드
│       │   ├── src/
│       │   │   ├── main.rs
│       │   │   └── commands/
│       │   │       ├── lift.rs      # invoke_lifter
│       │   │       └── file_io.rs
│       │   └── tauri.conf.json
│       ├── src/           # React + TypeScript
│       │   ├── App.tsx
│       │   ├── components/
│       │   │   ├── FileDropZone.tsx
│       │   │   ├── PointCloudViewer.tsx  # Three.js
│       │   │   └── ProgressPanel.tsx
│       │   └── hooks/
│       │       └── useLifter.ts
│       ├── package.json
│       └── vite.config.ts
└── scripts/
```

---

## 구현 로드맵

### Phase 1 — image_lifter 코어 (현재 단계)

- [ ] 프로젝트 구조 생성 (pyproject.toml, .venv)
- [ ] domain value objects 구현
- [ ] `image_lifter.proto` 작성 + 코드 생성
- [ ] VGGT adapter 구현 (HuggingFace 체크포인트)
- [ ] LiftImagesUseCase 구현
- [ ] PLY exporter 구현
- [ ] gRPC controller + DI container + main 구현
- [ ] CLI 테스트 (python -m apps.main)

### Phase 2 — phase_engine 스켈레톤

- [ ] Tauri v2 프로젝트 초기화 (`/PhaseVision/phase_engine/`)
- [ ] Rust tonic gRPC 클라이언트 → image_lifter 연동
- [ ] Tauri command: `lift_images(paths) → stream progress`
- [ ] React: FileDropZone + ProgressPanel
- [ ] Three.js PointCloud 뷰어 (PLY 파싱 + 렌더링)

### Phase 3 — Gaussian Splatting (이후)

- [ ] VGGT depth + poses → Gaussian 초기화
- [ ] mini-3DGS refinement
- [ ] phase_engine: WebGPU Gaussian splat 렌더러

---

## 기술 스택

### image_lifter
- Python 3.11+
- PyTorch + CUDA
- grpcio, grpcio-tools
- opencv-python (프레임 추출)
- open3d (PLY 저장)
- huggingface_hub (VGGT 모델 다운로드)
- typer (CLI)

### phase_engine
- Tauri v2 (Rust 1.77+)
- tonic (Rust gRPC)
- React 18 + TypeScript
- Three.js (3D 렌더링)
- Vite + TailwindCSS

---

## 참고 레퍼런스

- VGGT: https://github.com/facebookresearch/vggt
- phase_navigation 아키텍처: `/Users/chanchoen/PhaseVision/phase_navigation/`
- p_engine UI 구조: `/Users/chanchoen/Pspace/p_engine/`
- p_engine_cpp C API 패턴: `/Users/chanchoen/Pspace/p_engine_cpp/src/adapters/c_api/`

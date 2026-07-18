# Weekend Research Project Floorplan: Intelligent Lossless Compression Orchestrator

## 1) Project Goal
Build a **lossless archival container** that does **content-aware routing** before compression:
- inspect files
- classify file types / structures
- estimate compressibility
- choose a codec or pipeline per file or per chunk
- optionally deduplicate repeated data
- store everything inside a single custom container

The project is not trying to invent a magical universal compressor. It is an **orchestration layer** that picks the best reversible strategy for each piece of data.

---

## 2) What You Need Before Building

### A. Core Knowledge Inputs
You should have a basic understanding of:
- entropy and redundancy
- lossless vs lossy compression
- file signatures / magic bytes
- chunking and hashing
- dictionary-based compression
- container formats and manifests
- reversible preprocessing
- benchmark design

### B. Datasets to Test On
Prepare a mixed benchmark set so the system is not biased toward one file type.

#### Recommended test buckets
- **Text**: `.txt`, `.md`, `.csv`, `.log`, `.json`, `.xml`, source code
- **Documents**: `.pdf`, `.docx`, `.pptx`, `.xlsx`
- **Images**: `.png`, `.jpg`, `.webp`, `.bmp`
- **Audio**: `.mp3`, `.flac`, `.wav`
- **Video**: `.mp4`, `.mkv`
- **Archives**: `.zip`, `.rar`, `.7z`
- **Binary/app data**: `.exe`, `.dll`, `.bin`, `.iso`
- **Databases**: `.sqlite`, `.db`
- **Mixed folders**: a real project folder with many file types

#### Minimum benchmark set
- at least 10 files per category
- at least 1 folder with 100+ files
- at least 1 folder containing repeated assets
- at least 1 already-compressed dataset
- at least 1 highly compressible dataset

### C. Tools / Stack to Have
#### Suggested build stack
- **Python** for orchestration and experimentation
- **7-Zip / zstandard / brotli / lzma** for compression backends
- **SQLite or JSON** for manifest metadata
- **hashlib / xxhash** for file and chunk fingerprints
- **magic bytes detection** or file-type heuristics
- **numpy / pandas** for analysis
- **matplotlib** for benchmark plots

#### Optional advanced stack
- lightweight ML model for compressibility prediction
- FastAPI for a local API
- Rust or Go for high-performance container writing
- Redis / queue system if you later parallelize jobs

---

## 3) Project Thesis

The central hypothesis is:

> A dataset can be compressed better when the system first understands the content and then selects a reversible strategy per file, per block, or per class of file.

This can improve outcomes by:
- avoiding wasted compression on already-compressed files
- using stronger algorithms only where they help
- building shared dictionaries for similar files
- deduplicating repeated chunks across the archive
- applying reversible normalization where safe

---

## 4) High-Level System Floorplan

```text
Input Folder
   ↓
File Discovery
   ↓
Metadata Extraction
   ↓
Content Classification
   ↓
Compressibility Estimation
   ↓
Pipeline Selection
   ↓
Optional Reversible Preprocessing
   ↓
Per-file / Per-chunk Compression
   ↓
Deduplication / Dictionary Storage
   ↓
Custom Container Writer
   ↓
Manifest + Integrity Checks
```

---

## 5) Components You Should Build

### 5.1 File Discovery Layer
Responsible for:
- recursively scanning folders
- capturing file paths
- recording sizes and timestamps
- detecting duplicates by path and hash

Outputs:
- file list
- folder structure map
- baseline statistics

### 5.2 Metadata Extraction Layer
For each file, record:
- extension
- size
- first N bytes
- magic bytes
- entropy estimate
- line count for text-like files
- MIME/type guess
- hash digest
- modification timestamp

### 5.3 Content Classification Layer
Use simple rules first.

Example categories:
- text
- source code
- document
- image
- audio
- video
- archive
- database
- binary
- unknown

Start with heuristics before ML.

### 5.4 Compressibility Estimator
For each file or chunk, estimate:
- expected gain if compressed
- expected gain if deduplicated
- whether to store raw
- whether to split into chunks

Possible signals:
- entropy
- file type
- repeated byte patterns
- vocabulary repetition
- header structure
- similarity with prior files

### 5.5 Pipeline Selector
Based on classification and estimation, choose one of:
- store raw
- zstd
- lzma2
- brotli
- pmd-like strategy
- chunk deduplication
- dictionary compression
- format-specific reversible preprocessing

### 5.6 Reversible Preprocessing Layer
Only apply transforms that can be undone exactly.

Examples:
- canonicalize JSON formatting
- normalize XML whitespace and ordering where safe
- tokenization for text/code
- page-level reordering for databases
- structured field extraction followed by reconstruction

Important: only use transforms if decompression can restore the exact original bytes.

### 5.7 Container Writer
Store:
- manifest
- codec table
- chunk table
- dictionaries
- hashes
- file-to-chunk mapping
- original file metadata

The container should support:
- full reconstruction
- selective extraction
- integrity verification
- future codec extensibility

---

## 6) Data You Should Gather During Research

### File-level data
- file path
- file size
- extension
- MIME guess
- entropy score
- hash
- category label
- compression ratio per codec
- time taken per codec

### Chunk-level data
- chunk hash
- chunk size
- duplicate count
- similarity to other chunks
- codec benefit estimate

### Codec benchmark data
For each file type and each codec:
- compressed size
- compression time
- decompression time
- memory usage
- CPU usage
- whether the file shrank meaningfully

### Decision data
For each item the planner should know:
- input class
- selected transform
- selected codec
- whether dedup was used
- whether raw storage was chosen
- final ratio

---

## 7) Suggested Decision Logic

### Stage A: Fast rejection
Do not spend heavy compute on files that are likely already compressed.
Examples:
- JPG
- PNG
- MP4
- MKV
- MP3
- FLAC
- ZIP
- RAR
- 7z
- most PDFs

### Stage B: Strong compression candidates
Prioritize these:
- text
- source code
- logs
- CSV
- JSON
- XML
- raw binaries with repeated structure
- databases

### Stage C: Special handling
- identical files → store once, reference many times
- similar files → chunk and deduplicate
- structurally similar text → shared dictionary
- database-like files → page-aware processing

---

## 8) Step-by-Step Build Flow

### Phase 1: Baseline benchmark
1. Pick a mixed folder.
2. Compress it with ZIP, RAR, 7z, and zstd.
3. Record final size and compression time.
4. Classify each file type.
5. Identify which types shrink and which do not.

### Phase 2: File intelligence layer
6. Build a scanner that walks the directory tree.
7. Extract metadata and hashes.
8. Compute a basic entropy estimate.
9. Save results to JSON or SQLite.

### Phase 3: Rule-based planner
10. Create a rules engine.
11. Map file classes to codecs.
12. Add a “store raw” branch for poor candidates.
13. Log every decision.

### Phase 4: Container format
14. Design the archive manifest.
15. Define chunk table and codec table.
16. Implement encode/decode for one codec first.
17. Verify round-trip exactness.

### Phase 5: Deduplication
18. Add file-level duplicate detection.
19. Add fixed-size or rolling chunking.
20. Store repeated chunks by reference.
21. Rebuild files from chunk references.

### Phase 6: Dictionary learning
22. Gather a corpus of similar files.
23. Build shared dictionaries for text/code.
24. Measure whether shared dictionaries improve ratio.

### Phase 7: Optional ML layer
25. Train a small classifier for compressibility prediction.
26. Compare predictions to rule-based decisions.
27. Use ML only as a planner, not as the compressor itself.

### Phase 8: Final evaluation
28. Compare against ZIP, RAR, and 7z.
29. Compare size, speed, memory use, and recovery.
30. Write conclusions and limitations.

---

## 9) Suggested Container Spec

### Archive structure
```text
[Header]
[Manifest]
[File Entries]
[Chunk Index]
[Dictionaries]
[Compressed Payloads]
[Integrity Hashes]
[Footer]
```

### Manifest should include
- archive version
- codec list
- codec parameters
- original tree structure
- file offsets
- chunk references
- hash digests
- preprocessing flags

---

## 10) Evaluation Metrics

### Compression quality
- final archive size
- overall compression ratio
- per-file ratio
- per-category ratio

### Efficiency
- compression time
- decompression time
- memory usage
- CPU usage

### Correctness
- byte-for-byte reconstruction
- hash match after decode
- no metadata loss
- file tree reconstruction success

### Practicality
- ease of implementation
- speed of scanning
- portability of container
- extensibility for new codecs

---

## 11) What Success Looks Like

You are not aiming for universal dominance.
A successful result would be:
- better ratio than ZIP/RAR on mixed folders with lots of text, code, logs, and repeated assets
- no worse than standard tools on already-compressed media
- exact reconstruction
- clear decision logs showing why each codec was chosen

---

## 12) Likely Failure Modes

Expect these issues:
- no gain on media-heavy folders
- high CPU cost from over-processing
- overfitting rules to one dataset
- complicated manifest format
- dedup overhead exceeding gains for small files
- reversible preprocessing that accidentally changes bytes

---

## 13) Weekend Deliverables

By the end of the weekend, aim to have:
- a scanner
- a benchmark dataset
- a rule-based planner
- a basic custom container
- one working codec path
- reconstruction validation
- a benchmark report comparing against ZIP/RAR/7z

---

## 14) Recommended Build Order

1. Benchmark existing tools.
2. Build file scanner.
3. Add entropy and type detection.
4. Write rule-based codec selection.
5. Implement a simple container manifest.
6. Add deduplication.
7. Add dictionaries.
8. Add reversible preprocessing.
9. Add optional ML prediction.
10. Compare results and document findings.

---

## 15) Final Note
The best version of this project is not a magical compressor. It is an **adaptive compression system** that uses:
- file understanding
- reversible transforms
- codec routing
- deduplication
- shared dictionaries
- exact reconstruction

That is the real floorplan.


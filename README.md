<h1 align="center">MUIE-Bench</h1>
<h3 align="center">Read it. See it. Watch it. Hear it. Then point to it.</h3>
<p align="center">The benchmark for <b>Grounded Multimodal Universal Information Extraction</b>, version 3</p>

<p align="center">
<a href='https://huggingface.co/datasets/gMUIE/MUIE-Bench'><img src='https://img.shields.io/badge/%F0%9F%A4%97%20Download-MUIE--Bench%20v3-FFD21E'></a>
<a href='https://arxiv.org/abs/2406.03701'><img src='https://img.shields.io/badge/Paper-ACL%202024%20Findings-B31B1B'></a>
<a href='https://haofei.vip/MUIE/'><img src='https://img.shields.io/badge/Project-Page-2E7D32'></a>
<a href='https://github.com/scofield7419/MUIE-REAMO'><img src='https://img.shields.io/badge/Model-REAMO-1F5FBF'></a>
<a href='https://youtu.be/mg9ItO6s9V4'><img src='https://img.shields.io/badge/Video-YouTube-FF0000?logo=youtube'></a>
</p>

<p align="center"><img src="image/viewer-text-image-audio.png" width="92%" alt="One instance with text, image and audio, shown in the MUIE-Bench viewer"></p>

"A dog lay on the couch beside a pillow near the wall." You can read that sentence, see it in a photo, or hear someone say it. MUIE-Bench asks a model to do all three at once: extract **who**, **what** and **what happened** from any mix of text, image, audio and video, and show exactly **where** each answer comes from, down to the characters, the pixels, the video frames and the fraction of a second.

## What is new in v3

This is the third version of the MUIE data, greatly expanded in size, coverage and annotation.


- **The full training set is out.** 50,000 training instances + 5,000 test instances (including refined and upgraded versions of the original 3,000).
- **Every combination is covered.** v3 spans all tasks and all nine modality combinations of the earlier versions, and fills in the missing ones: NER, RE and EE are now available for each combination, 27 settings in total.
- **Grounding everywhere.** More than 98,000 image masks, 260,000 video-frame masks and 108,000 speech segments.
- **A question for every instance.** Each comes with a four-way question whose target is given only by its location, so a model has to look or listen before it can answer.
- **Multi-stage quality control.** Several rounds of checks on masks, speech, labels and questions, with tighter thresholds for the test set. See [Data construction](#data-construction).

v3 has its own test split. Scores reported on earlier versions are not comparable; please use v3 for new results and name the version you use.

## At a glance

| | Test | Train |
|---|---:|---:|
| **Instances** | **5,000** | **50,000** |
| Entities | 22,374 | 221,151 |
| Relations | 5,488 | 49,350 |
| Events | 3,530 | 34,812 |
| Image masks | 8,656 | 89,476 |
| Video-frame masks | 26,810 | 233,948 |
| Speech segments | 10,026 | 98,276 |
| Hours of speech | 6.1 | 61.0 |
| Relation types | 183 | 202 |
| Event types | 458 | 1,041 |

**Instances per setting (test / train)**

| Input | NER | RE | EE |
|---|---:|---:|---:|
| Image | 250 / 2,500 | 250 / 2,500 | 250 / 2,500 |
| Video | 105 / 1,042 | 105 / 1,042 | 250 / 2,500 |
| Audio | 250 / 2,500 | 250 / 2,500 | 104 / 1,042 |
| Text + Image | 250 / 2,500 | 250 / 2,500 | 250 / 2,500 |
| Text + Video | 104 / 1,042 | 104 / 1,042 | 250 / 2,500 |
| Text + Audio | 250 / 2,500 | 250 / 2,500 | 104 / 1,042 |
| Image + Audio | 104 / 1,042 | 250 / 2,500 | 104 / 1,042 |
| Video + Audio | 104 / 1,041 | 104 / 1,041 | 250 / 2,500 |
| Text + Image + Audio | 250 / 2,500 | 104 / 1,041 | 104 / 1,041 |

Modalities do not always agree. In 20,845 instances they describe the same content (*shared*); in 14,215, at least one carries something the others lack (*specific*); the remaining 19,940 have a single modality.

## The task

<p align="center"><img src="image/MUIE-task.png" width="72%" alt="Examples of grounded MUIE across modality combinations"></p>

| Task | Output |
|---|---|
| **NER** | `(entity, type)` |
| **RE** | `(subject, relation, object)` |
| **EE** | event type, trigger, and `(role, argument)` pairs |
| **Grounding** | text span, image mask, per-frame video mask, speech segment |
| **QA** | one of four options, about a target given only by its location |

In the target output, `<concept>` follows every entity that has a counterpart in a non-text input.

## Explore it in your browser

The repository comes with a viewer. It draws the masks, plays the frames and the speech, highlights the text, and filters all 55,000 instances by task, modality, source or label. It needs nothing beyond Python 3.8, and the archives can stay zipped.

```bash
python viewer/server.py --data MUIE-Bench
```

| Video + audio | Text + image |
|---|---|
| <img src="image/viewer-video-audio.png" alt="A cat, a faucet and a sink tracked across video frames, with the matching speech segments"> | <img src="image/viewer-text-image.png" alt="A giraffe scene with masks and relations"> |

<p align="center"><img src="image/viewer-overview.png" width="80%" alt="Overview page with label distributions"></p>

## Get the data

The data is hosted on Hugging Face: **[gMUIE/MUIE-Bench](https://huggingface.co/datasets/gMUIE/MUIE-Bench)** (about 23 GB).

```bash
pip install -U huggingface_hub
hf download gMUIE/MUIE-Bench --repo-type dataset --local-dir MUIE-Bench
```

```
MUIE-Bench/
├── annotations/
│   ├── test.jsonl          5,000 instances
│   └── train.jsonl         50,000 instances
├── images.zip
├── audio.zip               FLAC, 24 kHz
├── video_frames.zip        sampled JPEG frames
├── preview/                192 test instances for the web preview
├── viewer/
├── muie_bench.py           loader
└── SHA256SUMS
```

Read it with [`muie_bench.py`](muie_bench.py) (needs `numpy` and `Pillow`):

```python
from muie_bench import MUIEBench

data = MUIEBench("MUIE-Bench", split="test")
x = data[0]

x["instruction"], x["output"]          # prompt and target
image = data.image(x)                  # PIL image, or None
frames = data.frames(x)                # list of PIL images
speech = data.audio(x)                 # FLAC bytes, or None
masks = data.masks(x, x["entities"][0])  # boolean masks of one entity
```

<details>
<summary><b>Record format</b></summary>

| Field | Meaning |
|---|---|
| `id`, `split`, `task`, `modalities`, `cell` | identity and setting, e.g. `T+I/RE` |
| `alignment` | `single`, `shared` or `specific` |
| `text`, `image`, `audio`, `video` | the inputs; `null` when absent. `video.times` gives the time of each frame in seconds |
| `entities[]` | `name`, `type`, `text_span` (characters, end exclusive), `image_masks` (COCO RLE), `video_masks` (frame index to COCO RLE), `audio_segments` (`[start, end]` in seconds), `evidence` (modalities that support it) |
| `relations[]`, `events[]` | refer to entities by `id` |
| `instruction`, `output` | ready-made prompt and target |
| `qa` | `question`, `options`, `answer`, `target` (entity id), `ref_modality`, `stem`. Boxes in questions are `[x1, y1, x2, y2]` on a 0-1000 scale; frames are counted from 0 |
| `quality` | scores of the checks that apply to the instance |
| `source` | source dataset and record |

- `audio.transcript` and `quality` are reference fields. Do not give them to a model as input.
- An entity with empty `evidence` is an event argument named by the source but not present in the input.
- An event without a trigger span is visible only in the image or video.
- Some photos carry an EXIF rotation tag. Masks follow the stored pixels, so do not auto-rotate.

</details>

## Data construction

Entity, relation and event annotations start from nine established datasets, whose official splits are kept apart.

| Source | Contribution | Test / train |
|---|---|---:|
| [PSG](https://github.com/Jingkang50/OpenPSG) | COCO images, panoptic masks and relations | 1,308 / 13,828 |
| [SWiG](https://github.com/allenai/swig) | imSitu images, roles and boxes; masks by SAM 2.1 | 708 / 7,083 |
| [GMNER](https://github.com/NUSTM/GMNER) | Twitter posts, entities and boxes; masks by SAM 2.1 | 347 / 2,857 |
| [MNRE](https://github.com/thecharm/MNRE) | Twitter posts, entities and relations; boxes by Qwen3-VL, masks by SAM 2.1 | 53 / 398 |
| [VidOR](https://github.com/xdshang/VidVRD-helper) | YFCC videos, trajectories and relations; masks by SAM 2.1 | 626 / 6,250 |
| [VidSitu](https://vidsitu.org/) | movie clips, roles and captions; test boxes from the grounding annotations, training masks are model predictions | 750 / 7,500 |
| [Few-NERD](https://github.com/thunlp/Few-NERD) | Wikipedia sentences and entities | 500 / 5,000 |
| [Re-DocRED](https://github.com/tonytan48/Re-DocRED) | Wikipedia sentences and relations | 500 / 5,000 |
| [MAVEN-Arg](https://github.com/THU-KEG/MAVEN-Argument) | Wikipedia sentences, events and arguments | 208 / 2,084 |

1. **Masks.** Boxes are converted with SAM 2.1. A mask is kept only if its predicted IoU and its fit to the box pass a threshold.
2. **Text.** PSG, SWiG and VidOR have no text of their own, so theirs is written by gpt-5.4-mini from the annotations.
3. **Speech.** All speech is synthesised with Kokoro-82M. Whisper large-v3-turbo transcribes it back, and clips with a high word error rate or a misheard name are removed.
4. **Questions.** Written by gpt-5.4-mini or composed from commonsense facts. gpt-4.1-mini must find the keyed answer to be the only correct one.
5. **Grounding check.** gpt-5.4-mini reviews the boxes of all test images and videos, and of the MNRE and VidSitu training instances. Rejected instances are removed.
6. **Leakage.** Training instances that share a document, a text or a near-identical image with the test set are removed.

**Good to know**

- `quality.verifier_accept` is a model score, not an accuracy estimate: the checker also rejects roughly 10-20% of the boxes annotated in the source datasets. PSG, SWiG, VidOR and GMNER training instances were not checked this way and have no such field.
- Speech is clean and synthetic, and text written from annotations is simpler than natural text.
- Videos are sampled frames without their original sound.
- The same sentence, image or clip can appear under several modality combinations within a split.
- Label sets of the sources are not merged, so close meanings can have different names.

## License and terms of use

The images, video frames and posts are included so that the dataset can be used without collecting them again. We do not own them and grant no rights to them.

- Copyright stays with the original holders. The media remain subject to the terms of their sources: COCO (PSG), imSitu (SWiG), YFCC100M (VidOR), Twitter (GMNER, MNRE) and movie clips (VidSitu). The texts from Few-NERD, Re-DocRED and MAVEN-Arg, and all source annotations, remain under the licenses of those datasets.
- The dataset is provided for **non-commercial research only**. Users are responsible for checking and following the source terms, including before any redistribution or other use.
- Do not use the data to identify, contact or profile the people who appear in it.
- Rights holders can ask us to remove an item: open an issue [on GitHub](https://github.com/scofield7419/MUIE-Bench/issues) with its instance `id` or file path.
- Please cite the source datasets together with this one.

## Citation

```bibtex
@inproceedings{Zhang00W0LZ24,
  author    = {Meishan Zhang and Hao Fei and Bin Wang and Shengqiong Wu and Yixin Cao and Fei Li and Min Zhang},
  title     = {Recognizing Everything from All Modalities at Once: Grounded Multimodal Universal Information Extraction},
  booktitle = {Findings of the ACL},
  pages     = {14498--14511},
  year      = {2024}
}
```

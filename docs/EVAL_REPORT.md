# EVAL REPORT (TEST split)

Generated: 2026-12-17T02:25:58.191544+00:00 | Bootstrap CIs: 1000 resamples, seed 42.

## Summary Metrics

- **E1 Cross-Lingual Retrieval (n=1664):** Recall@5 raw=0.3708 [0.3491, 0.3942] -> centered=0.4069 [0.384, 0.4303] (MRR: 0.2737 -> 0.3142)
- **E2 Abstention (n=1864):** Precision=0.4779, Coverage=0.5097 at tau_hi=0.575, tau_lo=0.435
- **E3 Scam Intent (n=182):** kNN-exemplar AUROC=0.9976 vs Centroid AUROC=0.9973 (FPR@TPR0.9=0.008)
- **E4 Language Collapse (n=3763):** Purity@10 raw=0.3993 -> centered=0.3698 (ARI=0.0222)
- **E5 Gap-Map Audit:** 40 cells exported to `docs/E5_AUDIT.csv` (pending human verification in `HUMAN.md`)
- **E7 Sentence Audit:** 100 sentences exported to `docs/E7_AUDIT.csv` (pending human verification in `HUMAN.md`)

## Top-20 Error Analysis (E1 misses)

| ID | Lang | Script | Cause | Expected Pair | Predicted Sim | Excerpt |
|---|---|---|---|---|---:|---|
| `nc_clm_bn_01b0a64c1744` | bn | bengali | same_scam_near_dup | `ref_7ee0401043` | 0.4061 | রাজ্যে বিজেপির প্রাক্তন দুই সভাপতি দিলীপ ঘোষ ও সুকান্ত মজুমদারের সঙ্গে বসে গল্প করছেন তৃণমূল কংগ্রেসের রাজ্য সাধারণ সম্পাদক কুণাল ঘোষ। |
| `nc_clm_bn_02389664cbe4` | bn | bengali | same_scam_near_dup | `ref_b92c9e52f7` | 0.603 | JSSC-JPSC পরীক্ষায় অনিয়মের অভিযোগে আন্দোলনরত ছাত্র-ছাত্রীদের পাশে দাঁড়াতে ঝাড়খণ্ডে পৌঁছলেন ককরোচ জনতা পার্টির (CJP) প্রধান অভিজিৎ ডিপকে। |
| `nc_clm_bn_031bfbe6a4e5` | bn | bengali | short_text | `ref_8bc46bd910` | 0.4446 | মসজিদের পর, এবার ভারতে মুসলিমদের কবরস্থান ভাঙা হচ্ছে। |
| `nc_clm_bn_0733b5565f9e` | bn | bengali | short_text | `ref_45e314e816` | 0.5657 | নেপালে বন্যার পর ৪১ জন ইসলাম ধর্ম গ্রহণ করলেন। |
| `nc_clm_bn_08d42bc7fbcf` | bn | bengali | same_scam_near_dup | `ref_8bc46bd910` | 0.4656 | বাংলাদেশের ক্ষমতাসীন দল বিএনপি-র দুই সদস্য, বাবার সামনেই এক হিন্দু মহিলাকে ধর্ষণ করেছে। অত্যাচারের সেই দৃশ্য সকলের সামনে তুলে ধরছেন ওই মহিলা |
| `nc_clm_bn_127afc8671e4` | bn | bengali | same_scam_near_dup | `ref_8bc46bd910` | 0.4763 | প্রধানমন্ত্রী নরেন্দ্র মোদীর সাম্প্রতিক ব্রিগেড সমাবেশে বাইরে থেকে লোক এনেছে বিজেপি। |
| `nc_clm_bn_1525818f2517` | bn | bengali | same_scam_near_dup | `ref_b9aa82c77b` | 0.537 | ভবানীপুরে নির্বাচনী প্রচার করছেন বিজেপি প্রার্থী শুভেন্দু অধিকারী। কিন্তু তিনি গেলেও, ভবানীপুরের মানুষ দরজা খুলছেন না। তাই দরজা ধাক্কা দিচ্ছ |
| `nc_clm_bn_1c9fc73f8501` | bn | bengali | same_scam_near_dup | `ref_b9aa82c77b` | 0.6657 | ভিডিয়োতে মুখ্যমন্ত্রী মমতা বন্দ্যোপাধ্যায়কে বলতে শোনা যাচ্ছে, “দোকান ভেঙেছো, লুটপাট করেছো। বন্ধু! একটা শিব মন্দির ভাঙলে সেটা নিয়ে বিজেপি  |
| `nc_clm_bn_296f153579b5` | bn | bengali | same_scam_near_dup | `ref_8bc46bd910` | 0.603 | ধর্ম পরিবর্তন করলে নরেন্দ্র মোদিকে বিয়ে করতে তিনি প্রস্তুত, সাম্প্রতিক সাংবাদিক সম্মলনে জানিয়েছেন বাংলাদেশের প্রাক্তন প্রধানমন্ত্রী শেখ হা |
| `nc_clm_bn_2b10c4ad5e59` | bn | bengali | short_text | `ref_d9a0d455f0` | 0.3595 | কলকাতায় বড় জমায়েত করে বিক্ষোভ দেখাচ্ছে ছাত্ররা। |
| `nc_clm_bn_3780515a7eaf` | bn | bengali | same_scam_near_dup | `ref_aafe34194f` | 0.5361 | পয়লা নভেম্বর, ২০২৬ তারিখ, দিল্লির রামলীলা ময়দানে জনসভার আয়োজন করে ইন্ডিয়া ব্লক নেতৃত্ব। ভিডিয়োতে সেই জনসভায় আগত বিপুল ভিড়ের ড্রোন ফুট |
| `nc_clm_bn_39c9510494a3` | bn | bengali | same_scam_near_dup | `ref_d9a0d455f0` | 0.8932 | বিজেপির বঙ্গজয় উপলক্ষে বিনামূল্যে রিচার্জের ঘোষণা মোদী সরকারের? ভাইরাল পোস্টের সত্যতা জানুন |
| `nc_clm_bn_405c046f8ae2` | bn | bengali | same_scam_near_dup | `ref_d9a0d455f0` | 0.4565 | পশ্চিমবঙ্গের নির্বাচনী ফলাফলে বিজেপির বিপুল জয়ের পরেই, রোহিঙ্গারা জিনিসপত্র নিয়ে বাংলাদেশে চলে যাচ্ছে। |
| `nc_clm_bn_451a3df36f15` | bn | bengali | same_scam_near_dup | `ref_d9a0d455f0` | 0.4659 | স্বরাষ্ট্রমন্ত্রী অমিত শাহের সঙ্গে এক টেবিলে বসে মুখ্যমন্ত্রী মমতা বন্দ্যোপাধ্যায় খেতে দেখা যাচ্ছে। অনেকেই তৃণমূল ও বিজেপির ‘সেটিং’-এর দাবি |
| `nc_clm_bn_4636a07d67d5` | bn | bengali | same_scam_near_dup | `ref_8bc46bd910` | 0.496 | আম জনতা উন্নয়ন পার্টির প্রধান হুমায়ুন কবীর বলছেন, “বিজেপি আমাকে সমর্থন দিলে নেবো।” তৃণমূলের অভিযোগ, পর্দাফাঁস হয়েছে! নিজের মুখেই বিজেপির  |
| `nc_clm_bn_47687548348a` | bn | bengali | same_scam_near_dup | `ref_85eeb4c363` | 0.5351 | সোশ্যাল মিডিয়ায় একটি ভিডিয়ো ছড়িয়ে পড়েছে। যা পোস্ট করে দাবি করা হয়েছে যে, ভারতে পুলিশ মুসলিম যুবকদের মারধর ও হেনস্থা করছে। |
| `nc_clm_bn_4a1320ec100b` | bn | bengali | same_scam_near_dup | `ref_d9a0d455f0` | 0.5241 | ভারতের দু’জন খ্যাতনামা ব্যক্তি হিন্দু ধর্ম ছেড়ে ইসলাম গ্রহণ করেছেন। |
| `nc_clm_bn_4da21162f1eb` | bn | bengali | same_scam_near_dup | `ref_8bdb4aa586` | 0.5055 | মুম্বইয়ের কুরলার একটি পার্কে দম্পতিকে হেনস্থা ও মারধরের ঘটনায় অভিযুক্ত আট মুসলিম নাবালককে মুম্বই পুলিশ রাস্তায় ঘোরাচ্ছে। |
| `nc_clm_bn_529e7a87fc94` | bn | bengali | same_scam_near_dup | `ref_8bc46bd910` | 0.6783 | বিকাশ ভট্টাচার্যকে বলতে শোনা যাচ্ছে, “মেয়েরা হচ্ছে ভোগ্যপণ্য আর কিছুই না। মেয়েদের ভোগ করো, ফেলে দাও।” |
| `nc_clm_bn_5a68fc9eabca` | bn | bengali | same_scam_near_dup | `ref_d9a0d455f0` | 0.4949 | কলকাতার শিয়ালদহ স্টেশনে অনুরাগীদের সঙ্গে সেলফি তুললেন বলিউডের অভিনেতা আমির খান। |

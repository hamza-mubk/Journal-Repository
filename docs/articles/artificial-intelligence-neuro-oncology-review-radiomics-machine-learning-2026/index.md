# Artificial Intelligence in Neuro-Oncology: A Review of Radiomics and Machine Learning for Predicting Glioma Molecular Profiles

- **Authors:** Muhammad Hamza Mubarak, Muhammad Waleed
- **Affiliations:** Universitas Islam Indonesia
- **Journal:** International Journal of Clinical Science and Medical Research
- **Published:** 18 June 2026
- **Volume / issue / pages:** 6 / 6 / –
- **Type:** Review article
- **DOI:** https://doi.org/10.55677/ijcsmr/v6i6-11/2026
- **ISSN:** 2770-5803, 2770-582X
- **Publisher:** International Journal of Clinical Science and Medical Research
- **Licence:** CC BY https://creativecommons.org/licenses/by/4.0/
- **Page:** https://hamza-mubk.github.io/Journal-Repository/articles/artificial-intelligence-neuro-oncology-review-radiomics-machine-learning-2026/
- **PDF (this repository):** https://hamza-mubk.github.io/Journal-Repository/articles/artificial-intelligence-neuro-oncology-review-radiomics-machine-learning-2026/artificial-intelligence-neuro-oncology-review-radiomics-machine-learning-2026.pdf
- **PDF (publisher):** https://journalofmedical.org/storage/articles/pdf/articles_20260618_104420.pdf
- **OpenAlex:** https://openalex.org/W7165134127
- **Keywords:** glioma, radiogenomics, radiomics, machine learning, IDH mutation, 1p/19q codeletion, MGMT promoter methylation, ATRX loss, magnetic resonance imaging, deep learning, neuropathology, overfitting

## Abstract

Modern glioma diagnosis depends on molecular alterations that cannot be determined reliably from conventional imaging alone. Radiomics and machine learning attempt to bridge this gap by transforming magnetic resonance images into quantitative signatures associated with isocitrate dehydrogenase mutation, 1p/19q codeletion, O6-methylguanine-DNA methyltransferase promoter methylation, ATRX loss, and other clinically relevant profiles. This narrative review summarizes the principal workflows, reported performance, methodological limitations, and translational priorities of artificial intelligence in glioma radiogenomics. Evidence is strongest for noninvasive prediction of isocitrate dehydrogenase status, while results for 1p/19q and O6-methylguanine-DNA methyltransferase are promising but less stable across institutions. Handcrafted radiomics offers interpretability and modest data requirements, whereas deep learning can learn hierarchical spatial patterns but is more vulnerable to hidden confounding, scanner variation, and overfitting. Clinical adoption will require harmonized imaging, reproducible segmentation, transparent reporting, prospective multicenter validation, calibration analysis, and workflows that preserve tissue-based diagnosis as the reference standard. Artificial intelligence is therefore best viewed as a preoperative decision support and sampling tool rather than a replacement for neuropathology.

## Cite as

APA: Mubarak, M. H., & Waleed, M. (2026). Artificial Intelligence in Neuro-Oncology: A Review of Radiomics and Machine Learning for Predicting Glioma Molecular Profiles. International Journal of Clinical Science and Medical Research, 6(6). https://doi.org/10.55677/ijcsmr/v6i6-11/2026

Vancouver: Mubarak MH, Waleed M. Artificial Intelligence in Neuro-Oncology: A Review of Radiomics and Machine Learning for Predicting Glioma Molecular Profiles. International Journal of Clinical Science and Medical Research. 2026;6(6). doi:10.55677/ijcsmr/v6i6-11/2026

## Full text

_Extracted from the openly licensed PDF._

International Journal of Clinical Science and Medical Research
ISSN(print): 2770-5803, ISSN(online): 2770-582X
Volume 06 Issue 06 June 2026
DOI: https://doi.org/10.55677/IJCSMR/V6I6-11/2026, Impact Factor: 8.005
Page No : 216-221

Artificial Intelligence in Neuro-Oncology: A Review of Radiomics and Machine
Learning for Predicting Glioma Molecular Profiles
Muhammad Hamza Mubarak1, Muhammad Waleed2
1
2

Faculty of Medicine, Universitas Islam Indonesia, Indonesia
Faculty of Mathematics and Natural Science, Universitas Islam Indonesia, Indonesia
ABSTRACT
Published Online: June 18, 2026
Modern glioma diagnosis depends on molecular alterations that cannot be determined reliably from
conventional imaging alone. Radiomics and machine learning attempt to bridge this gap by
transforming magnetic resonance images into quantitative signatures associated with isocitrate
dehydrogenase mutation, 1p/19q codeletion, O6-methylguanine-DNA methyltransferase promoter
methylation, ATRX loss, and other clinically relevant profiles. This narrative review summarizes the
principal workflows, reported performance, methodological limitations, and translational priorities of
artificial intelligence in glioma radiogenomics. Evidence is strongest for noninvasive prediction of
isocitrate dehydrogenase status, while results for 1p/19q and O6-methylguanine-DNA KEYWORDS:
methyltransferase are promising but less stable across institutions. Handcrafted radiomics offers artificial intelligence;
interpretability and modest data requirements, whereas deep learning can learn hierarchical spatial glioma;
radiomics;
patterns but is more vulnerable to hidden confounding, scanner variation, and overfitting. Clinical radiogenomics;
adoption will require harmonized imaging, reproducible segmentation, transparent reporting, machine
learning;
prospective multicenter validation, calibration analysis, and workflows that preserve tissue-based magnetic
resonance
diagnosis as the reference standard. Artificial intelligence is therefore best viewed as a preoperative imaging;
molecular
decision support and sampling tool rather than a replacement for neuropathology.
biomarkers

1. INTRODUCTION
Diffuse gliomas are no longer classified by morphology
alone. The fifth edition of the World Health Organization
classification integrates histologic findings with molecular
alterations, particularly isocitrate dehydrogenase (IDH) status
and chromosome 1p/19q codeletion, to define adult type
diffuse gliomas (Louis et al., 2021; WHO Classification of
Tumours Editorial Board, 2021). This shift improves
diagnostic precision, yet it also exposes a practical problem.
Definitive molecular characterization usually depends on
tissue obtained through biopsy or resection, while treatment
planning often begins before a complete molecular report is
available.
Corresponding Author: Muhammad Hamza Mubarak
*Cite this Article: Mubarak, M.H., Waleed, M. (2026).
Artificial Intelligence in Neuro-Oncology: A Review of
Radiomics and Machine Learning for Predicting Glioma
Molecular Profiles. International Journal of Clinical
Science and Medical Research, 6(6), 216-221.
https://doi.org/10.55677/IJCSMR/V6I6-11/2026

216

Magnetic resonance imaging (MRI) contains information
beyond visible anatomy. Tumor intensity, shape, texture,
diffusion, perfusion, and spatial relationships may reflect
cellularity, angiogenesis, necrosis, and microenvironmental
heterogeneity. Radiomics converts these patterns into
numerical features, while radiogenomics links imaging
phenotypes to genomic or epigenomic states (Lambin et al.,
2017; Singh et al., 2021). Machine learning can then combine
imaging and clinical variables to estimate a molecular profile
before surgery.
The clinical attraction is clear, but reported performance must
be interpreted cautiously. Many studies are retrospective,
single center, and based on public datasets with incomplete
control of acquisition differences. High internal accuracy
may fall when a model encounters a new scanner, institution,
patient population, or segmentation protocol (Kawaguchi et
al., 2021; Nayak et al., 2024). This review examines what
current methods can predict, why results vary, and what is
still required before an imaging based virtual biopsy becomes
dependable.

Available at: https://journalofmedical.org/

Muhammad H.M. et al, Artificial Intelligence in Neuro-Oncology: A Review of Radiomics and Machine
Learning for Predicting Glioma Molecular Profiles
2. FROM MRI TO A MOLECULAR PREDICTION
A conventional radiomics pipeline begins with MRI
acquisition and preprocessing, followed by tumor
segmentation, feature extraction, feature reduction, model
training, and validation. Common sequences include T1
weighted, contrast enhanced T1 weighted, T2 weighted, and
fluid attenuated inversion recovery imaging. Diffusion and
perfusion may add biologic information, although their
availability and protocol variability can limit generalizability.
Intensity normalization, resampling, registration, and bias
field correction are important because many texture features
are sensitive to voxel size and signal distribution.
Handcrafted radiomics typically measures first order
intensity statistics, shape, and texture matrices. PyRadiomics
has improved computational accessibility, while the Image
Biomarker Standardisation Initiative has provided reference
definitions and benchmark values (van Griethuysen et al.,

2017; Zwanenburg et al., 2020). Feature selection is essential
because a small cohort can otherwise be overwhelmed by
hundreds or thousands of correlated variables. Logistic
regression, support vector machines, random forests, and
gradient boosting remain common because they can perform
well in limited datasets and allow partial inspection of feature
importance.
Deep learning replaces part of this engineered pipeline with
convolutional or transformer based networks that learn image
representations directly. It may also combine segmentation
and molecular classification in a single model. This reduces
dependence on handcrafted descriptors, but it does not
eliminate preprocessing bias. A network may exploit age,
tumor location, acquisition artifacts, or dataset specific
characteristics that correlate with the label without
representing tumor biology. Saliency maps are useful for
inspection, yet they do not prove biological validity.

Figure 1. Proposed workflow for MRI based glioma molecular profiling. Suggested elements: MRI acquisition,
preprocessing, tumor segmentation, handcrafted radiomics or deep feature extraction, feature selection, model training,
internal validation, external validation, calibration, and clinical decision support.
3. PREDICTION OF MAJOR GLIOMA MOLECULAR
PROFILES
3.1 IDH Mutation
IDH status is the most mature imaging target. IDH mutant
gliomas often occur in younger patients and show imaging
phenotypes that differ from IDH wildtype tumors, including
location and growth pattern. Early radiomic studies showed
that multiparametric MRI could stratify molecular and
clinical phenotypes, and subsequent convolutional networks
reported strong discrimination in multi institutional datasets
(Kickingereder et al., 2016; Chang et al., 2018). A recent

217

meta analysis of machine learning radiomics reported a
pooled area under the curve of approximately 0.90, with
sensitivity and specificity near 0.83 and 0.84, respectively
(Chen et al., 2024). These results support real preoperative
value, particularly when molecular testing is delayed or tissue
sampling is constrained.
Even for IDH, performance is not uniform. Glioma grade,
MRI sequence selection, inclusion of age and location, and
validation design materially affect results. Models that
include clinical variables may outperform image only
systems because age and tumor site carry genuine diagnostic

Available at: https://journalofmedical.org/

Muhammad H.M. et al, Artificial Intelligence in Neuro-Oncology: A Review of Radiomics and Machine
Learning for Predicting Glioma Molecular Profiles
information. That benefit is clinically acceptable, but it
should be described as multimodal prediction rather than pure
image based inference.
3.2 1p/19q Codeletion
Complete 1p/19q codeletion is required for the diagnosis of
oligodendroglioma in an IDH mutant diffuse glioma. Deep
learning and texture based studies have reported useful
discrimination from T2 and contrast enhanced MRI,
including early convolutional approaches and later automated
networks (Akkus et al., 2017; Kim et al., 2019; Yogananda et
al., 2021a). Nevertheless, the target is more difficult than IDH
because codeletion must be considered within the IDH
mutant population, class sizes are often unbalanced, and
histologic or molecular labels may come from different
testing platforms. A staged model that first predicts IDH and
then evaluates 1p/19q may better reflect the diagnostic
hierarchy, although error can accumulate across stages.
3.3 MGMT Promoter Methylation
MGMT promoter methylation is clinically relevant because it
is associated with greater benefit from alkylating
chemotherapy in glioblastoma. MRI based radiomics and

deep learning studies have reported high internal
performance, including a T2 weighted network that combined
tumor segmentation and methylation prediction (Yogananda
et al., 2021b). However, systematic evaluations show
substantial heterogeneity related to assay method,
methylation threshold, tumor definition, image sequence, and
validation strategy (Chen et al., 2022; Leone et al., 2025).
MGMT prediction is therefore promising as a supportive
estimate, but current evidence does not justify replacing
laboratory testing.
3.4 Additional Markers and Integrated Classification
Research has expanded toward ATRX, TERT promoter
mutation, EGFR amplification, CDKN2A/B deletion, and
combined molecular classes. These targets may benefit from
multitask learning because several alterations are biologically
and diagnostically related. Integrated models can also predict
the final WHO category rather than a single marker. The
appeal is high, but the label space becomes more complex and
some classes remain rare. Multicenter datasets with
standardized molecular ground truth are therefore more
important than increasingly elaborate architectures.

Table 1. Clinical interpretation of commonly predicted glioma molecular profiles
Target

Clinical relevance

IDH mutation

Defines major adult diffuse
Most consistent radiomic and Dataset shift and dependence
glioma groups and informs
deep learning performance
on grade, age, and location
prognosis

1p/19q codeletion

Required
for
Promising, especially
oligodendroglioma diagnosis in
multiparametric MRI
IDH mutant tumors

MGMT promoter methylation

Predicts benefit from alkylating Variable but potentially useful Assay heterogeneity and weak
therapy in glioblastoma
as supportive evidence
external reproducibility

ATRX,
TERT,
CDKN2A/B

Refines
classification,
Early evidence and growing Rare labels, incomplete testing,
prognosis,
and
biologic
multitask approaches
limited multicenter validation
interpretation

EGFR,

4. MODEL EVALUATION AND REPRODUCIBILITY
Model evaluation should extend beyond accuracy.
Discrimination should be reported with confidence intervals,
while calibration should show whether predicted probabilities
correspond to observed risk. Sensitivity, specificity, positive
predictive value, and negative predictive value depend on
prevalence and may change across clinical settings. Decision
curve analysis can estimate whether a model adds net benefit
at plausible thresholds. External validation must use patients
from a genuinely independent institution or time period, not
a random subdivision of the same dataset.
Reproducibility is weakened by manual segmentation,
inconsistent MRI preprocessing, feature instability, and
information leakage. Segmentation remains a major source of
variance, although automated methods developed through

218

Current AI evidence

Main limitation

with

Smaller
cohorts,
class
imbalance,
hierarchical
labeling

initiatives such as the Brain Tumor Segmentation challenge
have reduced labor and improved consistency (Menze et al.,
2015; Bakas et al., 2017). Feature selection, normalization,
and augmentation must be performed within each training
fold. If they are conducted before the data split, test
information can leak into model development and inflate
performance.
Reporting frameworks provide a practical safeguard. CLAIM
emphasizes transparent description of datasets, reference
standards, model design, evaluation, and failure analysis,
while TRIPOD and PROBAST address prediction model
reporting and risk of bias (Collins et al., 2015; Mongan et al.,
2020; Wolff et al., 2019). The 2024 CLAIM update further
reflects the need for clearer documentation of fairness,
generalizability, and clinical context (Tejani et al., 2024).

Available at: https://journalofmedical.org/

Muhammad H.M. et al, Artificial Intelligence in Neuro-Oncology: A Review of Radiomics and Machine
Learning for Predicting Glioma Molecular Profiles
Table 2. Minimum requirements for a clinically credible glioma radiogenomics study
Domain

Minimum expectation

Cohort

Consecutive or clearly sampled patients with explicit
Reduces spectrum and selection bias
inclusion criteria

Reference standard

Validated molecular testing with assay and threshold reported Prevents ambiguous or inconsistent labels

Imaging

Sequence parameters, preprocessing, harmonization, and Allows replication and assessment of
missing data described
scanner effects

Segmentation

Method, annotator experience, and reproducibility analysis Quantifies a major source of feature
reported
variability

Validation

Independent external cohort with calibration and confidence Tests
transportability
intervals
memorization

Transparency

Code, model details, and preferably deidentified data or test
Supports verification and safe reuse
set access

5. CLINICAL TRANSLATION AND FUTURE
DIRECTIONS
The most realistic near term role is decision support before
surgery. A calibrated model could suggest the probability of
an IDH mutant tumor, support operative planning, prioritize
molecular tests, or identify regions for targeted biopsy. It may
also help when tissue is scant, risky to obtain, or potentially
unrepresentative of a heterogeneous lesion. The model output
should be presented with uncertainty and integrated with age,
symptoms, tumor location, and conventional radiologic
interpretation.
Several developments may improve translation. First,
federated learning can permit multicenter training without
centralizing identifiable images. Second, harmonization
methods can reduce scanner and protocol effects, although
they must be validated without erasing biological signal.

Reason

rather

than

Third, multitask models may jointly segment tumors and
predict several molecular endpoints. Fourth, prospective
silent deployment can reveal calibration drift and workflow
problems before predictions influence care. Finally,
uncertainty estimation and selective prediction can allow a
model to abstain when a case falls outside its training
distribution.
Clinical utility will depend less on a small gain in area under
the curve than on trustworthy behavior in difficult cases.
Models should be tested across institutions, demographic
groups, tumor grades, and acquisition protocols. They should
also be compared with neuroradiologists and with simple
clinical baselines. A complex network that does not
outperform age, location, and a few semantic MRI features
may have limited practical value.1

Figure 2. Suggested clinical integration of an AI based virtual biopsy. Suggested elements: preoperative MRI, model
probability with confidence or abstention flag, neuroradiologist review, multidisciplinary discussion, surgical sampling,
molecular laboratory confirmation, and feedback for monitoring model drift.

219

Available at: https://journalofmedical.org/

Muhammad H.M. et al, Artificial Intelligence in Neuro-Oncology: A Review of Radiomics and Machine
Learning for Predicting Glioma Molecular Profiles
6. CONCLUSION
Radiomics and machine learning can extract molecularly
relevant information from routine glioma MRI, with the
strongest evidence currently supporting IDH prediction.
Models for 1p/19q codeletion, MGMT promoter methylation,
and additional alterations remain promising but show greater
variability across cohorts and methods. The field is moving
from proof of concept toward clinically oriented validation,
yet tissue based molecular diagnosis remains indispensable.
Progress will depend on reproducible preprocessing,
standardized labels, external validation, calibrated
probabilities, transparent reporting, and prospective
evaluation within real neuro-oncology workflows. Used
cautiously, artificial intelligence may become a valuable
preoperative companion that guides sampling and decision
making without overstating the certainty of an imaging
derived molecular profile.
REFERENCES
1. Akkus, Z., Ali, I., Sedlar, J., Kline, T. L., Agrawal,
J. P., Parney, I. F., Giannini, C., & Erickson, B. J.
(2017). Predicting 1p/19q chromosomal deletion of
low-grade gliomas from MR images using deep
learning. Journal of Digital Imaging, 30(4), 469–
476.
2. Al-Rahbi, A., et al. (2024). Uses of artificial
intelligence in glioma: A systematic review. Sultan
Qaboos University Medical Journal, 24, 3–18.
3. Bakas, S., Akbari, H., Sotiras, A., Bilello, M.,
Rozycki, M., Kirby, J. S., Freymann, J. B., Farahani,
K., & Davatzikos, C. (2017). Advancing The Cancer
Genome Atlas glioma MRI collections with expert
segmentation labels and radiomic features.
Scientific Data, 4, 170117.
4. Chang, K., Bai, H. X., Zhou, H., Su, C., Bi, W. L.,
Agbodza, E., Kavouridis, V. K., Senders, J. T.,
Boaro, A., Beers, A., Zhang, B., Capellini, A., Liao,
W., Shen, Q., Li, X., Xiao, B., Cryan, J.,
Ramkissoon, S., Ramkissoon, L., ... Huang, R. Y.
(2018). Residual convolutional neural network for
the determination of IDH status in low and high
grade gliomas from MR imaging. Clinical Cancer
Research, 24(5), 1073–1081.
5. Chen, S., et al. (2022). Predicting MGMT promoter
methylation in diffuse gliomas using deep learning
with MRI: A systematic review and meta-analysis.
European Radiology, 32, 2496–2508.
6. Chen, X., et al. (2024). Diagnostic accuracy of
machine learning based radiomics for prediction of
IDH mutation in glioma: A systematic review and
meta-analysis. Frontiers in Oncology, 14, 1376228.
7. Collins, G. S., Reitsma, J. B., Altman, D. G., &
Moons, K. G. M. (2015). Transparent reporting of a
multivariable prediction model for individual

220

prognosis or diagnosis: The TRIPOD statement.
Annals of Internal Medicine, 162(1), 55–63.
8. Fan, H., et al. (2024). Artificial intelligence based
MRI radiomics and radiogenomics in glioma.
Cancer Imaging, 24, 37.
9. Kawaguchi, R. K., et al. (2021). Assessing versatile
machine learning models for glioma radiogenomic
studies across hospitals. Cancers, 13(14), 3611.
10. Kickingereder, P., et al. (2016). Radiomic profiling
of glioblastoma: Identifying an imaging predictor of
patient survival with improved performance over
established clinical and radiologic risk models.
Radiology, 280(3), 880–889.
11. Kim, D., et al. (2019). Prediction of 1p/19q
codeletion in diffuse glioma patients using
preoperative multiparametric magnetic resonance
imaging. European Radiology, 29, 6188–6198.
12. Lambin, P., Leijenaar, R. T. H., Deist, T. M.,
Peerlings, J., de Jong, E. E. C., van Timmeren, J.,
Sanduleanu, S., Larue, R. T. H. M., Even, A. J. G.,
Jochems, A., van Wijk, Y., Woodruff, H., van Soest,
J., Lustberg, T., Roelofs, E., van Elmpt, W., Dekker,
A., Mottaghy, F. M., Wildberger, J. E., & Walsh, S.
(2017). Radiomics: The bridge between medical
imaging and personalized medicine. Nature
Reviews Clinical Oncology, 14(12), 749–762.
13. Leone, A., et al. (2025). Virtual biopsy for
prediction of MGMT promoter methylation status in
gliomas: A systematic review of radiomics and deep
learning. Diagnostics, 15(3), 251.
14. Louis, D. N., Perry, A., Wesseling, P., Brat, D. J.,
Cree, I. A., Figarella-Branger, D., Hawkins, C., Ng,
H. K., Pfister, S. M., Reifenberger, G., Soffietti, R.,
von Deimling, A., & Ellison, D. W. (2021). The
2021 WHO classification of tumors of the central
nervous system: A summary. Neuro-Oncology,
23(8), 1231–1251.
15. Menze, B. H., et al. (2015). The multimodal brain
tumor image segmentation benchmark. IEEE
Transactions on Medical Imaging, 34(10), 1993–
2024.
16. Mongan, J., Moy, L., & Kahn, C. E., Jr. (2020).
Checklist for artificial intelligence in medical
imaging: A guide for authors and reviewers.
Radiology: Artificial Intelligence, 2(2), e200029.
17. Nayak, S. S., et al. (2024). Quality assessment of
MRI radiomics based machine learning studies for
glioma classification: A systematic review.
Diagnostics, 14, 2707.
18. Singh, G., Manjila, S., Sakla, N., True, A., Wardeh,
A. H., Beig, N., Vaysberg, A., Matthews, J.,
Prasanna, P., & Spektor, V. (2021). Radiomics and
radiogenomics in gliomas: A contemporary update.
British Journal of Cancer, 125, 641–657.

Available at: https://journalofmedical.org/

Muhammad H.M. et al, Artificial Intelligence in Neuro-Oncology: A Review of Radiomics and Machine
Learning for Predicting Glioma Molecular Profiles
19. Tejani, A. S., et al. (2024). Checklist for artificial
intelligence in medical imaging: 2024 update.
Radiology: Artificial Intelligence, 6(4), e240300.
20. van Griethuysen, J. J. M., Fedorov, A., Parmar, C.,
Hosny, A., Aucoin, N., Narayan, V., Beets-Tan, R.
G. H., Fillion-Robin, J. C., Pieper, S., & Aerts, H. J.
W. L. (2017). Computational radiomics system to
decode the radiographic phenotype. Cancer
Research, 77(21), e104–e107.
21. WHO Classification of Tumours Editorial Board.
(2021). Central nervous system tumours (5th ed.,
Vol. 6). International Agency for Research on
Cancer.
22. Wolff, R. F., Moons, K. G. M., Riley, R. D.,
Whiting, P. F., Westwood, M., Collins, G. S.,
Reitsma, J. B., Kleijnen, J., & Mallett, S. (2019).
PROBAST: A tool to assess the risk of bias and
applicability of prediction model studies. Annals of
Internal Medicine, 170(1), 51–58.
23. Yogananda, C. G. B., et al. (2021a). A novel fully
automated MRI based deep learning method for
classification of 1p/19q codeletion status in brain
gliomas. Neuro-Oncology Advances, 3(1), vdab004.
24. Yogananda, C. G. B., et al. (2021b). MRI based deep
learning method for determining glioma MGMT
promoter methylation status. American Journal of
Neuroradiology, 42(5), 845–852.
25. Zwanenburg, A., Vallières, M., Abdalah, M. A.,
Aerts, H. J. W. L., Andrearczyk, V., Apte, A.,
Ashrafinia, S., Bakas, S., Beukinga, R. J., Boellaard,
R., Bogowicz, M., Boldrini, L., Buvat, I., Cook, G.
J. R., Davatzikos, C., Depeursinge, A., Desseroit, M.
C., Dinapoli, N., Dinh, C. V., ... Löck, S. (2020). The
Image Biomarker Standardisation Initiative:
Standardized quantitative radiomics for high
throughput image based phenotyping. Radiology,
295(2), 328–338.

221

Available at: https://journalofmedical.org/

## References

1. Akkus, Z., Ali, I., Sedlar, J., Kline, T. L., Agrawal, J. P., Parney, I. F., Giannini, C., & Erickson, B. J. (2017). Predicting 1p/19q chromosomal deletion of low-grade gliomas from MR images using deep learning. Journal of Digital Imaging, 30(4), 469– 476.
2. Al-Rahbi, A., et al. (2024). Uses of artificial intelligence in glioma: A systematic review. Sultan Qaboos University Medical Journal, 24, 3–18. https://doi.org/10.3892/mi.2024.164
3. Bakas, S., Akbari, H., Sotiras, A., Bilello, M., Rozycki, M., Kirby, J. S., Freymann, J. B., Farahani, K., & Davatzikos, C. (2017). Advancing The Cancer Genome Atlas glioma MRI collections with expert segmentation labels and radiomic features. https://doi.org/10.1038/sdata.2017.117
4. Scientific Data, 4, 170117.
5. Chang, K., Bai, H. X., Zhou, H., Su, C., Bi, W. L., Agbodza, E., Kavouridis, V. K., Senders, J. T., Boaro, A., Beers, A., Zhang, B., Capellini, A., Liao, W., Shen, Q., Li, X., Xiao, B., Cryan, J., Ramkissoon, S., Ramkissoon, L., ... Huang, R. Y. (2018). Residual convolutional neural network for the determination of IDH status in low and high grade gliomas from MR imaging. Clinical Cancer Research, 24(5), 1073–1081. https://doi.org/10.1158/1078-0432.ccr-17-2236
6. Chen, S., et al. (2022). Predicting MGMT promoter methylation in diffuse gliomas using deep learning with MRI: A systematic review and meta-analysis. https://doi.org/10.3390/jcm11123445
7. European Radiology, 32, 2496–2508.
8. Chen, X., et al. (2024). Diagnostic accuracy of machine learning based radiomics for prediction of IDH mutation in glioma: A systematic review and meta-analysis. Frontiers in Oncology, 14, 1376228.
9. Collins, G. S., Reitsma, J. B., Altman, D. G., & Moons, K. G. M. (2015). Transparent reporting of a multivariable prediction model for individual prognosis or diagnosis: The TRIPOD statement. Annals of Internal Medicine, 162(1), 55–63. https://doi.org/10.7326/m14-0697
10. Fan, H., et al. (2024). Artificial intelligence based MRI radiomics and radiogenomics in glioma. https://doi.org/10.1186/s40644-024-00682-y
11. Kawaguchi, R. K., et al. (2021). Assessing versatile machine learning models for glioma radiogenomic studies across hospitals. Cancers, 13(14), 3611. https://doi.org/10.3390/cancers13143611
12. Kickingereder, P., et al. (2016). Radiomic profiling of glioblastoma: Identifying an imaging predictor of patient survival with improved performance over established clinical and radiologic risk models. Radiology, 280(3), 880–889. https://doi.org/10.1148/radiol.2016160845
13. Kim, D., et al. (2019). Prediction of 1p/19q codeletion in diffuse glioma patients using preoperative multiparametric magnetic resonance imaging. European Radiology, 29, 6188–6198. https://doi.org/10.3389/fncom.2019.00052
14. Lambin, P., Leijenaar, R. T. H., Deist, T. M., Peerlings, J., de Jong, E. E. C., van Timmeren, J., Sanduleanu, S., Larue, R. T. H. M., Even, A. J. G., Jochems, A., van Wijk, Y., Woodruff, H., van Soest, J., Lustberg, T., Roelofs, E., van Elmpt, W., Dekker, A., Mottaghy, F. M., Wildberger, J. E., & Walsh, S. (2017). Radiomics: The bridge between medical imaging and personalized medicine. Nature Reviews Clinical Oncology, 14(12), 749–762. https://doi.org/10.1038/nrclinonc.2017.141
15. Leone, A., et al. (2025). Virtual biopsy for prediction of MGMT promoter methylation status in gliomas: A systematic review of radiomics and deep learning. Diagnostics, 15(3), 251.
16. Louis, D. N., Perry, A., Wesseling, P., Brat, D. J., Cree, I. A., Figarella-Branger, D., Hawkins, C., Ng, H. K., Pfister, S. M., Reifenberger, G., Soffietti, R., von Deimling, A., & Ellison, D. W. (2021). The 2021 WHO classification of tumors of the central nervous system: A summary. Neuro-Oncology, 23(8), 1231–1251. https://doi.org/10.1093/neuonc/noab106
17. Menze, B. H., et al. (2015). The multimodal brain tumor image segmentation benchmark. IEEE Transactions on Medical Imaging, 34(10), 1993– 2024.
18. Mongan, J., Moy, L., & Kahn, C. E., Jr. (2020). Checklist for artificial intelligence in medical imaging: A guide for authors and reviewers. Radiology: Artificial Intelligence, 2(2), e200029. https://doi.org/10.1148/ryai.2020200029
19. Nayak, S. S., et al. (2024). Quality assessment of MRI radiomics based machine learning studies for glioma classification: A systematic review. Diagnostics, 14, 2707.
20. Singh, G., Manjila, S., Sakla, N., True, A., Wardeh, A. H., Beig, N., Vaysberg, A., Matthews, J., Prasanna, P., & Spektor, V. (2021). Radiomics and radiogenomics in gliomas: A contemporary update. https://doi.org/10.1038/s41416-021-01387-w
21. British Journal of Cancer, 125, 641–657. Available at: https://journalofmedical.org/ Muhammad H.M. et al, Artificial Intelligence in Neuro-Oncology: A Review of Radiomics and Machine Learning for Predicting Glioma Molecular Profiles https://doi.org/10.55677/ijcsmr/v6i6-11/2026
22. Tejani, A. S., et al. (2024). Checklist for artificial intelligence in medical imaging: 2024 update. Radiology: Artificial Intelligence, 6(4), e240300.
23. van Griethuysen, J. J. M., Fedorov, A., Parmar, C., Hosny, A., Aucoin, N., Narayan, V., Beets-Tan, R. G. H., Fillion-Robin, J. C., Pieper, S., & Aerts, H. J. W. L. (2017). Computational radiomics system to decode the radiographic phenotype. Cancer Research, 77(21), e104–e107. https://doi.org/10.1158/0008-5472.can-17-0339
24. WHO Classification of Tumours Editorial Board. (2021). Central nervous system tumours (5th ed., Vol. 6). International Agency for Research on Cancer.
25. Wolff, R. F., Moons, K. G. M., Riley, R. D., Whiting, P. F., Westwood, M., Collins, G. S., Reitsma, J. B., Kleijnen, J., & Mallett, S. (2019). PROBAST: A tool to assess the risk of bias and applicability of prediction model studies. Annals of Internal Medicine, 170(1), 51–58. https://doi.org/10.7326/m18-1376
26. Yogananda, C. G. B., et al. (2021a). A novel fully automated MRI based deep learning method for classification of 1p/19q codeletion status in brain gliomas. Neuro-Oncology Advances, 3(1), vdab004. https://doi.org/10.1093/noajnl/vdaa066
27. Yogananda, C. G. B., et al. (2021b). MRI based deep learning method for determining glioma MGMT promoter methylation status. American Journal of Neuroradiology, 42(5), 845–852.
28. Zwanenburg, A., Vallières, M., Abdalah, M. A., Aerts, H. J. W. L., Andrearczyk, V., Apte, A., Ashrafinia, S., Bakas, S., Beukinga, R. J., Boellaard, R., Bogowicz, M., Boldrini, L., Buvat, I., Cook, G. J. R., Davatzikos, C., Depeursinge, A., Desseroit, M. C., Dinapoli, N., Dinh, C. V., ... Löck, S. (2020). The Image Biomarker Standardisation Initiative: Standardized quantitative radiomics for high throughput image based phenotyping. Radiology, 295(2), 328–338. Available at: https://journalofmedical.org/ https://doi.org/10.1148/radiol.2020191145

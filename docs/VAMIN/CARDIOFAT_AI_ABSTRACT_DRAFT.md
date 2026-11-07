# CardioFat AI abstract draft

Proposed competition track: Track 3 MedTech Innovation HealthTech Pitch. Confirm eligibility with the organizing committee.

Title: CardioFat AI a geometry preserving platform for epicardial adipose tissue annotation and quantification on cardiac computed tomography

Authors: TO BE PROVIDED. Presenting author: TO BE CONFIRMED.
Affiliations: Department, institution, city and country TO BE PROVIDED.
Corresponding author: name, email and phone TO BE PROVIDED. ORCID optional.
Keywords: Epicardial adipose tissue; Computed tomography; Medical image annotation; Physical geometry; Human review.

## Summary

CardioFat AI is a local research prototype supporting cardiac computed tomography ingestion, geometry-preserving mask annotation, experimental segmentation and volume measurement. Synthetic software tests assess technical integrity. Expert-approved anatomical protocols, verified reference annotations and clinical validation remain necessary before evaluating segmentation accuracy or using results in clinical care.

## Abstract text

### Background

Quantifying epicardial adipose tissue on cardiac computed tomography requires reliable tissue identification, anatomical compartment definition and preservation of physical image geometry. Software errors and uncertain reference annotations can undermine reproducible measurements.

### Innovation

CardioFat AI provides a local processing platform connecting Digital Imaging and Communications in Medicine ingestion, Hounsfield unit conversion, region-of-interest editing, experimental segmentation, physical volume calculation and human review through a shared backend for Web and desktop clients.

### Methods and product development

The modular Python pipeline validates series identity, physical slice order, orientation and spacing. Mask geometry is checked against the source volume before measurement or overlay. Revisions preserve original results. Annotation governance records protocol, provenance, review status and patient-level split eligibility. Deterministic synthetic fixtures exercise imaging and application workflows without using patient images as software test fixtures.

### Results and validation

An independent technical audit executed 100 synthetic tests successfully, including application programming interface integration and geometry-preserving export read-back. Targeted corrections reject lateral slice-origin displacement and invalid mask values before reconstruction or measurement. Existing bitmap annotation semantics and correspondence to source scans remain unverified. No qualified pretrained model has been integrated, and no segmentation accuracy or clinical performance has been measured.

### Impact and future application

The prototype provides software infrastructure for expert-reviewed annotation and reproducible measurement research. Next steps require an approved anatomical protocol, authorized reference cases, verified image-mask alignment and prospective usability assessment. Clinical utility and generalizability remain to be established.

## Submission preparation notes

DRAFT ONLY. Not submitted. Template reviewed: 260807_VMEC_ABSTRACT SUBMISSION TEMPLATE.docx. Title is below 25 words; summary is below 50 words; structured abstract is below 300 words. The template gives conflicting summary limits (300 words in the main table, 50 in author instructions); the stricter limit is used. No references or figure included in the abstract. Test count refers to the completed audit run, not clinical validation; update after final verification if required.

Author approval, originality, ethics/consent applicability, conflicts, funding and copyright declarations require author confirmation. No declaration is checked on anyone's behalf. The original Word template is preserved. This editable Markdown draft can be transferred into the template after authorship and track confirmation.

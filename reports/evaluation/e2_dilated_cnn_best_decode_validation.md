# e2_dilated_cnn_best_decode on validation

| Metric | Value |
| --- | ---: |
| n_docs | 9915 |
| n_entities | 81770 |
| detection_recall | 0.9852 |
| char_precision | 0.8672 |
| char_recall | 0.9921 |
| type_macro_f1 | 0.9769 |
| type_accuracy | 0.9821 |
| ms_per_doc | 3.1023 |

## Per label

| Label | Support | Detection recall | Type F1 |
| --- | ---: | ---: | ---: |
| api_key | 597 | 1.000 | 0.972 |
| bank_routing_number | 677 | 1.000 | 0.992 |
| biometric_identifier | 1072 | 1.000 | 0.999 |
| certificate_license_number | 736 | 1.000 | 0.984 |
| credit_debit_card | 911 | 1.000 | 0.997 |
| date_of_birth | 1263 | 1.000 | 0.989 |
| device_identifier | 502 | 1.000 | 0.960 |
| employee_id | 1047 | 1.000 | 0.993 |
| fax_number | 681 | 1.000 | 0.872 |
| gender | 449 | 1.000 | 0.998 |
| health_plan_beneficiary_number | 643 | 1.000 | 0.981 |
| ipv4 | 932 | 1.000 | 0.997 |
| ipv6 | 504 | 1.000 | 0.998 |
| license_plate | 729 | 1.000 | 0.995 |
| mac_address | 536 | 1.000 | 0.998 |
| medical_record_number | 694 | 1.000 | 0.983 |
| phone_number | 2471 | 1.000 | 0.965 |
| ssn | 507 | 1.000 | 0.977 |
| swift_bic | 513 | 1.000 | 0.995 |
| tax_id | 263 | 1.000 | 0.946 |
| vehicle_identifier | 1003 | 0.999 | 0.996 |
| account_number | 954 | 0.999 | 0.967 |
| url | 4382 | 0.999 | 0.999 |
| customer_id | 1673 | 0.997 | 0.987 |
| pin | 580 | 0.997 | 0.972 |
| country | 2848 | 0.996 | 0.986 |
| email | 4982 | 0.994 | 0.998 |
| last_name | 4413 | 0.994 | 0.978 |
| coordinate | 817 | 0.994 | 0.995 |
| postcode | 842 | 0.993 | 0.987 |
| county | 597 | 0.992 | 0.984 |
| first_name | 5961 | 0.991 | 0.977 |
| company_name | 8451 | 0.991 | 0.989 |
| national_id | 315 | 0.990 | 0.961 |
| date_time | 1398 | 0.989 | 0.985 |
| state | 1881 | 0.987 | 0.934 |
| unique_id | 235 | 0.987 | 0.856 |
| date | 7608 | 0.986 | 0.993 |
| http_cookie | 571 | 0.986 | 0.989 |
| religious_belief | 498 | 0.986 | 0.976 |
| street_address | 1663 | 0.985 | 0.995 |
| employment_status | 716 | 0.985 | 0.982 |
| city | 1941 | 0.985 | 0.919 |
| language | 634 | 0.984 | 0.957 |
| password | 812 | 0.984 | 0.990 |
| blood_type | 475 | 0.981 | 0.998 |
| race_ethnicity | 733 | 0.981 | 0.919 |
| user_name | 1300 | 0.978 | 0.974 |
| cvv | 351 | 0.977 | 0.993 |
| time | 2134 | 0.969 | 0.989 |
| sexuality | 228 | 0.961 | 0.993 |
| political_view | 396 | 0.952 | 0.958 |
| education_level | 1032 | 0.946 | 0.991 |
| age | 466 | 0.921 | 0.983 |
| occupation | 3153 | 0.847 | 0.984 |

## Slice: locale

| Value | Docs | Detection recall | Char precision |
| --- | ---: | ---: | ---: |
| intl | 4957 | 0.986 | 0.870 |
| us | 4958 | 0.985 | 0.864 |

## Slice: document_format

| Value | Docs | Detection recall | Char precision |
| --- | ---: | ---: | ---: |
| structured | 4794 | 0.981 | 0.830 |
| unstructured | 5121 | 0.990 | 0.918 |

## Slice: domain

| Value | Docs | Detection recall | Char precision |
| --- | ---: | ---: | ---: |
| Agriculture | 248 | 0.994 | 0.875 |
| Automotive | 354 | 0.987 | 0.879 |
| Biotechnology | 326 | 0.989 | 0.892 |
| Chemicals | 194 | 0.991 | 0.889 |
| Civil Rights | 364 | 0.982 | 0.830 |
| Construction | 376 | 0.993 | 0.871 |
| Consumer Goods | 248 | 0.990 | 0.881 |
| Cybersecurity | 384 | 0.984 | 0.913 |
| Ecommerce | 346 | 0.988 | 0.874 |
| Education | 310 | 0.969 | 0.751 |
| Energy | 306 | 0.997 | 0.940 |
| Entertainment | 342 | 0.984 | 0.867 |
| Finance | 370 | 0.990 | 0.842 |
| Government | 336 | 0.981 | 0.849 |
| Healthcare | 370 | 0.979 | 0.785 |
| Hospitality | 306 | 0.983 | 0.867 |
| Identity Management | 380 | 0.992 | 0.875 |
| Identity Verification Services | 350 | 0.986 | 0.827 |
| Insurance | 316 | 0.982 | 0.847 |
| Legal | 341 | 0.978 | 0.837 |
| Logistics | 352 | 0.988 | 0.906 |
| Manufacturing | 230 | 0.987 | 0.905 |
| Media | 308 | 0.971 | 0.869 |
| Non-Profit | 360 | 0.982 | 0.877 |
| Pharmaceuticals | 276 | 0.988 | 0.860 |
| Real Estate | 356 | 0.982 | 0.840 |
| Retail | 310 | 0.992 | 0.867 |
| Technology | 423 | 0.987 | 0.910 |
| Telecommunications | 381 | 0.988 | 0.888 |
| Transportation | 352 | 0.987 | 0.846 |

## Slice: value seen in training

An entity is *seen* when its value (case/whitespace-insensitive) occurs as a PII span in
the training split. In production almost every value is unseen.

| Group | Entities | Detection recall | Label-mix adjusted |
| --- | ---: | ---: | ---: |
| seen | 45382 | 0.983 | 0.967 |
| unseen | 36388 | 0.988 | 0.937 |

Unseen share of entities: 0.445. The raw recalls mix different
labels (reused values are mostly names, companies and dates; unseen ones mostly IDs).
The adjusted column weights both groups' per-label recall by each label's total support,
over the 40 labels with at least 20 entities per group
(0.875 of entities). **Memorisation gap** (adjusted seen - unseen): **+0.030**.

Per label (labels with at least 50 seen and 50 unseen entities, largest recall gap first):

| Label | Seen | Seen recall | Unseen | Unseen recall | Gap |
| --- | ---: | ---: | ---: | ---: | ---: |
| occupation | 2904 | 0.871 | 249 | 0.570 | +0.301 |
| time | 1959 | 0.978 | 175 | 0.869 | +0.109 |
| date | 7270 | 0.991 | 338 | 0.893 | +0.097 |
| city | 1695 | 0.989 | 246 | 0.955 | +0.034 |
| company_name | 5623 | 0.997 | 2828 | 0.978 | +0.018 |
| first_name | 5438 | 0.993 | 523 | 0.977 | +0.016 |
| street_address | 521 | 0.994 | 1142 | 0.981 | +0.014 |
| password | 471 | 0.989 | 341 | 0.977 | +0.013 |
| coordinate | 245 | 1.000 | 572 | 0.991 | +0.009 |
| last_name | 3455 | 0.996 | 958 | 0.987 | +0.008 |
| user_name | 246 | 0.980 | 1054 | 0.978 | +0.001 |
| url | 993 | 1.000 | 3389 | 0.999 | +0.001 |
| api_key | 62 | 1.000 | 535 | 1.000 | +0.000 |
| biometric_identifier | 191 | 1.000 | 881 | 1.000 | +0.000 |
| certificate_license_number | 71 | 1.000 | 665 | 1.000 | +0.000 |
| credit_debit_card | 166 | 1.000 | 745 | 1.000 | +0.000 |
| date_of_birth | 308 | 1.000 | 955 | 1.000 | +0.000 |
| device_identifier | 91 | 1.000 | 411 | 1.000 | +0.000 |
| employee_id | 566 | 1.000 | 481 | 1.000 | +0.000 |
| health_plan_beneficiary_number | 147 | 1.000 | 496 | 1.000 | +0.000 |
| ipv6 | 177 | 1.000 | 327 | 1.000 | +0.000 |
| mac_address | 176 | 1.000 | 360 | 1.000 | +0.000 |
| medical_record_number | 157 | 1.000 | 537 | 1.000 | +0.000 |
| phone_number | 187 | 1.000 | 2284 | 1.000 | +0.000 |
| tax_id | 70 | 1.000 | 193 | 1.000 | +0.000 |
| customer_id | 252 | 0.992 | 1421 | 0.998 | -0.006 |
| account_number | 105 | 0.990 | 849 | 1.000 | -0.010 |
| postcode | 311 | 0.984 | 531 | 0.998 | -0.014 |
| http_cookie | 130 | 0.954 | 441 | 0.995 | -0.042 |
| date_time | 50 | 0.880 | 1348 | 0.993 | -0.113 |

# e4_dilated_cnn_recall on validation

| Metric | Value |
| --- | ---: |
| n_docs | 9915 |
| n_entities | 81770 |
| detection_recall | 0.9669 |
| char_precision | 0.9611 |
| char_recall | 0.9813 |
| type_macro_f1 | 0.9811 |
| type_accuracy | 0.9854 |
| ms_per_doc | 4.9223 |

## Per label

| Label | Support | Detection recall | Type F1 |
| --- | ---: | ---: | ---: |
| api_key | 597 | 1.000 | 0.984 |
| bank_routing_number | 677 | 1.000 | 0.996 |
| date_of_birth | 1263 | 1.000 | 0.989 |
| device_identifier | 502 | 1.000 | 0.961 |
| fax_number | 681 | 1.000 | 0.881 |
| ipv4 | 932 | 1.000 | 0.999 |
| ipv6 | 504 | 1.000 | 0.999 |
| ssn | 507 | 1.000 | 0.982 |
| phone_number | 2471 | 1.000 | 0.967 |
| biometric_identifier | 1072 | 0.999 | 0.998 |
| employee_id | 1047 | 0.999 | 0.997 |
| credit_debit_card | 911 | 0.999 | 0.998 |
| url | 4382 | 0.998 | 0.999 |
| mac_address | 536 | 0.998 | 0.999 |
| swift_bic | 513 | 0.998 | 0.996 |
| account_number | 954 | 0.998 | 0.981 |
| certificate_license_number | 736 | 0.997 | 0.984 |
| medical_record_number | 694 | 0.997 | 0.990 |
| tax_id | 263 | 0.996 | 0.957 |
| vehicle_identifier | 1003 | 0.996 | 0.996 |
| health_plan_beneficiary_number | 643 | 0.995 | 0.991 |
| coordinate | 817 | 0.994 | 0.996 |
| customer_id | 1673 | 0.993 | 0.990 |
| email | 4982 | 0.993 | 0.999 |
| license_plate | 729 | 0.992 | 0.995 |
| country | 2848 | 0.992 | 0.988 |
| pin | 580 | 0.988 | 0.981 |
| gender | 449 | 0.987 | 0.998 |
| county | 597 | 0.987 | 0.987 |
| national_id | 315 | 0.984 | 0.974 |
| street_address | 1663 | 0.984 | 0.995 |
| unique_id | 235 | 0.983 | 0.855 |
| last_name | 4413 | 0.980 | 0.982 |
| company_name | 8451 | 0.979 | 0.989 |
| date | 7608 | 0.978 | 0.996 |
| password | 812 | 0.977 | 0.993 |
| first_name | 5961 | 0.976 | 0.981 |
| language | 634 | 0.975 | 0.961 |
| date_time | 1398 | 0.974 | 0.987 |
| postcode | 842 | 0.973 | 0.992 |
| http_cookie | 571 | 0.972 | 0.995 |
| blood_type | 475 | 0.971 | 1.000 |
| religious_belief | 498 | 0.968 | 0.974 |
| city | 1941 | 0.965 | 0.936 |
| state | 1881 | 0.960 | 0.942 |
| employment_status | 716 | 0.958 | 0.990 |
| user_name | 1300 | 0.955 | 0.985 |
| cvv | 351 | 0.954 | 0.999 |
| sexuality | 228 | 0.943 | 0.995 |
| time | 2134 | 0.942 | 0.995 |
| political_view | 396 | 0.934 | 0.963 |
| race_ethnicity | 733 | 0.933 | 0.927 |
| education_level | 1032 | 0.903 | 0.996 |
| age | 466 | 0.852 | 0.992 |
| occupation | 3153 | 0.622 | 0.990 |

## Slice: locale

| Value | Docs | Detection recall | Char precision |
| --- | ---: | ---: | ---: |
| intl | 4957 | 0.968 | 0.961 |
| us | 4958 | 0.965 | 0.961 |

## Slice: document_format

| Value | Docs | Detection recall | Char precision |
| --- | ---: | ---: | ---: |
| structured | 4794 | 0.957 | 0.951 |
| unstructured | 5121 | 0.979 | 0.973 |

## Slice: domain

| Value | Docs | Detection recall | Char precision |
| --- | ---: | ---: | ---: |
| Agriculture | 248 | 0.973 | 0.976 |
| Automotive | 354 | 0.977 | 0.967 |
| Biotechnology | 326 | 0.976 | 0.974 |
| Chemicals | 194 | 0.979 | 0.963 |
| Civil Rights | 364 | 0.949 | 0.951 |
| Construction | 376 | 0.976 | 0.948 |
| Consumer Goods | 248 | 0.979 | 0.974 |
| Cybersecurity | 384 | 0.969 | 0.969 |
| Ecommerce | 346 | 0.973 | 0.967 |
| Education | 310 | 0.939 | 0.925 |
| Energy | 306 | 0.989 | 0.986 |
| Entertainment | 342 | 0.954 | 0.953 |
| Finance | 370 | 0.976 | 0.953 |
| Government | 336 | 0.962 | 0.949 |
| Healthcare | 370 | 0.958 | 0.933 |
| Hospitality | 306 | 0.968 | 0.969 |
| Identity Management | 380 | 0.981 | 0.971 |
| Identity Verification Services | 350 | 0.974 | 0.967 |
| Insurance | 316 | 0.964 | 0.967 |
| Legal | 341 | 0.956 | 0.954 |
| Logistics | 352 | 0.973 | 0.977 |
| Manufacturing | 230 | 0.966 | 0.973 |
| Media | 308 | 0.945 | 0.954 |
| Non-Profit | 360 | 0.961 | 0.961 |
| Pharmaceuticals | 276 | 0.971 | 0.952 |
| Real Estate | 356 | 0.971 | 0.949 |
| Retail | 310 | 0.971 | 0.956 |
| Technology | 423 | 0.967 | 0.966 |
| Telecommunications | 381 | 0.975 | 0.964 |
| Transportation | 352 | 0.960 | 0.970 |

## Slice: value seen in training

An entity is *seen* when its value (case/whitespace-insensitive) occurs as a PII span in
the training split. In production almost every value is unseen.

| Group | Entities | Detection recall | Label-mix adjusted |
| --- | ---: | ---: | ---: |
| seen | 45382 | 0.957 | 0.944 |
| unseen | 36388 | 0.979 | 0.905 |

Unseen share of entities: 0.445. The raw recalls mix different
labels (reused values are mostly names, companies and dates; unseen ones mostly IDs).
The adjusted column weights both groups' per-label recall by each label's total support,
over the 40 labels with at least 20 entities per group
(0.875 of entities). **Memorisation gap** (adjusted seen - unseen): **+0.039**.

Per label (labels with at least 50 seen and 50 unseen entities, largest recall gap first):

| Label | Seen | Seen recall | Unseen | Unseen recall | Gap |
| --- | ---: | ---: | ---: | ---: | ---: |
| occupation | 2904 | 0.645 | 249 | 0.353 | +0.292 |
| date | 7270 | 0.984 | 338 | 0.834 | +0.150 |
| time | 1959 | 0.951 | 175 | 0.846 | +0.105 |
| company_name | 5623 | 0.994 | 2828 | 0.949 | +0.045 |
| user_name | 246 | 0.988 | 1054 | 0.948 | +0.040 |
| city | 1695 | 0.969 | 246 | 0.939 | +0.030 |
| first_name | 5438 | 0.978 | 523 | 0.950 | +0.028 |
| last_name | 3455 | 0.985 | 958 | 0.959 | +0.026 |
| postcode | 311 | 0.987 | 531 | 0.964 | +0.023 |
| street_address | 521 | 0.990 | 1142 | 0.981 | +0.010 |
| coordinate | 245 | 1.000 | 572 | 0.991 | +0.009 |
| tax_id | 70 | 1.000 | 193 | 0.995 | +0.005 |
| password | 471 | 0.979 | 341 | 0.974 | +0.005 |
| certificate_license_number | 71 | 1.000 | 665 | 0.997 | +0.003 |
| mac_address | 176 | 1.000 | 360 | 0.997 | +0.003 |
| url | 993 | 1.000 | 3389 | 0.998 | +0.002 |
| credit_debit_card | 166 | 1.000 | 745 | 0.999 | +0.001 |
| biometric_identifier | 191 | 1.000 | 881 | 0.999 | +0.001 |
| api_key | 62 | 1.000 | 535 | 1.000 | +0.000 |
| date_of_birth | 308 | 1.000 | 955 | 1.000 | +0.000 |
| device_identifier | 91 | 1.000 | 411 | 1.000 | +0.000 |
| ipv6 | 177 | 1.000 | 327 | 1.000 | +0.000 |
| employee_id | 566 | 0.998 | 481 | 1.000 | -0.002 |
| medical_record_number | 157 | 0.994 | 537 | 0.998 | -0.005 |
| phone_number | 187 | 0.995 | 2284 | 1.000 | -0.005 |
| customer_id | 252 | 0.988 | 1421 | 0.994 | -0.006 |
| account_number | 105 | 0.990 | 849 | 0.999 | -0.008 |
| health_plan_beneficiary_number | 147 | 0.986 | 496 | 0.998 | -0.012 |
| http_cookie | 130 | 0.946 | 441 | 0.980 | -0.033 |
| date_time | 50 | 0.640 | 1348 | 0.987 | -0.347 |

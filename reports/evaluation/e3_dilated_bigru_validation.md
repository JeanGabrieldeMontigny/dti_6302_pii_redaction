# e3_dilated_bigru on validation

| Metric | Value |
| --- | ---: |
| n_docs | 9915 |
| n_entities | 81770 |
| detection_recall | 0.9577 |
| char_precision | 0.9790 |
| char_recall | 0.9752 |
| type_macro_f1 | 0.9828 |
| type_accuracy | 0.9867 |
| ms_per_doc | 8.6779 |

## Per label

| Label | Support | Detection recall | Type F1 |
| --- | ---: | ---: | ---: |
| bank_routing_number | 677 | 1.000 | 0.996 |
| date_of_birth | 1263 | 1.000 | 0.987 |
| fax_number | 681 | 1.000 | 0.898 |
| mac_address | 536 | 1.000 | 1.000 |
| ssn | 507 | 1.000 | 0.985 |
| phone_number | 2471 | 1.000 | 0.971 |
| biometric_identifier | 1072 | 0.999 | 0.998 |
| employee_id | 1047 | 0.999 | 0.991 |
| credit_debit_card | 911 | 0.999 | 0.998 |
| api_key | 597 | 0.998 | 0.982 |
| certificate_license_number | 736 | 0.997 | 0.992 |
| ipv4 | 932 | 0.997 | 0.999 |
| url | 4382 | 0.996 | 0.999 |
| tax_id | 263 | 0.996 | 0.954 |
| device_identifier | 502 | 0.996 | 0.979 |
| medical_record_number | 694 | 0.996 | 0.985 |
| vehicle_identifier | 1003 | 0.995 | 0.997 |
| health_plan_beneficiary_number | 643 | 0.994 | 0.991 |
| email | 4982 | 0.993 | 0.999 |
| license_plate | 729 | 0.993 | 0.994 |
| account_number | 954 | 0.993 | 0.984 |
| country | 2848 | 0.992 | 0.988 |
| customer_id | 1673 | 0.992 | 0.989 |
| swift_bic | 513 | 0.992 | 0.998 |
| ipv6 | 504 | 0.990 | 1.000 |
| gender | 449 | 0.989 | 0.993 |
| coordinate | 817 | 0.988 | 0.996 |
| county | 597 | 0.982 | 0.989 |
| last_name | 4413 | 0.980 | 0.987 |
| first_name | 5961 | 0.976 | 0.983 |
| street_address | 1663 | 0.975 | 0.996 |
| national_id | 315 | 0.975 | 0.984 |
| company_name | 8451 | 0.974 | 0.993 |
| password | 812 | 0.972 | 0.995 |
| unique_id | 235 | 0.970 | 0.904 |
| state | 1881 | 0.970 | 0.939 |
| date_time | 1398 | 0.969 | 0.986 |
| language | 634 | 0.968 | 0.963 |
| postcode | 842 | 0.966 | 0.993 |
| user_name | 1300 | 0.962 | 0.983 |
| pin | 580 | 0.960 | 0.981 |
| cvv | 351 | 0.960 | 0.996 |
| http_cookie | 571 | 0.958 | 0.995 |
| city | 1941 | 0.957 | 0.942 |
| race_ethnicity | 733 | 0.952 | 0.922 |
| date | 7608 | 0.951 | 0.995 |
| sexuality | 228 | 0.947 | 0.991 |
| religious_belief | 498 | 0.940 | 0.968 |
| employment_status | 716 | 0.939 | 0.992 |
| blood_type | 475 | 0.933 | 0.999 |
| time | 2134 | 0.898 | 0.995 |
| education_level | 1032 | 0.897 | 0.999 |
| political_view | 396 | 0.894 | 0.957 |
| age | 466 | 0.811 | 0.992 |
| occupation | 3153 | 0.543 | 0.992 |

## Slice: locale

| Value | Docs | Detection recall | Char precision |
| --- | ---: | ---: | ---: |
| intl | 4957 | 0.958 | 0.979 |
| us | 4958 | 0.957 | 0.979 |

## Slice: document_format

| Value | Docs | Detection recall | Char precision |
| --- | ---: | ---: | ---: |
| structured | 4794 | 0.945 | 0.973 |
| unstructured | 5121 | 0.973 | 0.986 |

## Slice: domain

| Value | Docs | Detection recall | Char precision |
| --- | ---: | ---: | ---: |
| Agriculture | 248 | 0.970 | 0.986 |
| Automotive | 354 | 0.963 | 0.984 |
| Biotechnology | 326 | 0.968 | 0.986 |
| Chemicals | 194 | 0.975 | 0.983 |
| Civil Rights | 364 | 0.946 | 0.975 |
| Construction | 376 | 0.966 | 0.974 |
| Consumer Goods | 248 | 0.965 | 0.983 |
| Cybersecurity | 384 | 0.958 | 0.979 |
| Ecommerce | 346 | 0.967 | 0.981 |
| Education | 310 | 0.919 | 0.961 |
| Energy | 306 | 0.977 | 0.991 |
| Entertainment | 342 | 0.948 | 0.975 |
| Finance | 370 | 0.962 | 0.964 |
| Government | 336 | 0.951 | 0.968 |
| Healthcare | 370 | 0.954 | 0.975 |
| Hospitality | 306 | 0.956 | 0.981 |
| Identity Management | 380 | 0.977 | 0.987 |
| Identity Verification Services | 350 | 0.975 | 0.983 |
| Insurance | 316 | 0.952 | 0.988 |
| Legal | 341 | 0.948 | 0.977 |
| Logistics | 352 | 0.967 | 0.985 |
| Manufacturing | 230 | 0.963 | 0.987 |
| Media | 308 | 0.933 | 0.972 |
| Non-Profit | 360 | 0.940 | 0.980 |
| Pharmaceuticals | 276 | 0.963 | 0.975 |
| Real Estate | 356 | 0.963 | 0.980 |
| Retail | 310 | 0.960 | 0.975 |
| Technology | 423 | 0.952 | 0.979 |
| Telecommunications | 381 | 0.968 | 0.982 |
| Transportation | 352 | 0.964 | 0.984 |

## Slice: value seen in training

An entity is *seen* when its value (case/whitespace-insensitive) occurs as a PII span in
the training split. In production almost every value is unseen.

| Group | Entities | Detection recall | Label-mix adjusted |
| --- | ---: | ---: | ---: |
| seen | 45382 | 0.942 | 0.932 |
| unseen | 36388 | 0.977 | 0.898 |

Unseen share of entities: 0.445. The raw recalls mix different
labels (reused values are mostly names, companies and dates; unseen ones mostly IDs).
The adjusted column weights both groups' per-label recall by each label's total support,
over the 40 labels with at least 20 entities per group
(0.875 of entities). **Memorisation gap** (adjusted seen - unseen): **+0.035**.

Per label (labels with at least 50 seen and 50 unseen entities, largest recall gap first):

| Label | Seen | Seen recall | Unseen | Unseen recall | Gap |
| --- | ---: | ---: | ---: | ---: | ---: |
| occupation | 2904 | 0.562 | 249 | 0.325 | +0.237 |
| time | 1959 | 0.911 | 175 | 0.754 | +0.156 |
| date | 7270 | 0.957 | 338 | 0.811 | +0.147 |
| company_name | 5623 | 0.987 | 2828 | 0.947 | +0.041 |
| first_name | 5438 | 0.979 | 523 | 0.941 | +0.038 |
| city | 1695 | 0.960 | 246 | 0.931 | +0.030 |
| user_name | 246 | 0.984 | 1054 | 0.956 | +0.027 |
| password | 471 | 0.983 | 341 | 0.956 | +0.027 |
| last_name | 3455 | 0.986 | 958 | 0.960 | +0.025 |
| street_address | 521 | 0.981 | 1142 | 0.972 | +0.009 |
| tax_id | 70 | 1.000 | 193 | 0.995 | +0.005 |
| device_identifier | 91 | 1.000 | 411 | 0.995 | +0.005 |
| certificate_license_number | 71 | 1.000 | 665 | 0.997 | +0.003 |
| api_key | 62 | 1.000 | 535 | 0.998 | +0.002 |
| credit_debit_card | 166 | 1.000 | 745 | 0.999 | +0.001 |
| biometric_identifier | 191 | 1.000 | 881 | 0.999 | +0.001 |
| phone_number | 187 | 1.000 | 2284 | 1.000 | +0.000 |
| date_of_birth | 308 | 1.000 | 955 | 1.000 | +0.000 |
| mac_address | 176 | 1.000 | 360 | 1.000 | +0.000 |
| coordinate | 245 | 0.988 | 572 | 0.988 | -0.000 |
| customer_id | 252 | 0.992 | 1421 | 0.992 | -0.000 |
| employee_id | 566 | 0.998 | 481 | 1.000 | -0.002 |
| medical_record_number | 157 | 0.994 | 537 | 0.996 | -0.003 |
| url | 993 | 0.993 | 3389 | 0.997 | -0.004 |
| health_plan_beneficiary_number | 147 | 0.986 | 496 | 0.996 | -0.010 |
| http_cookie | 130 | 0.946 | 441 | 0.961 | -0.015 |
| postcode | 311 | 0.952 | 531 | 0.974 | -0.022 |
| ipv6 | 177 | 0.972 | 327 | 1.000 | -0.028 |
| account_number | 105 | 0.952 | 849 | 0.998 | -0.045 |
| date_time | 50 | 0.620 | 1348 | 0.982 | -0.362 |

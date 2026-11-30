# e2_dilated_cnn on validation

| Metric | Value |
| --- | ---: |
| n_docs | 9915 |
| n_entities | 81770 |
| detection_recall | 0.9527 |
| char_precision | 0.9815 |
| char_recall | 0.9728 |
| type_macro_f1 | 0.9805 |
| type_accuracy | 0.9855 |
| ms_per_doc | 3.0357 |

## Per label

| Label | Support | Detection recall | Type F1 |
| --- | ---: | ---: | ---: |
| bank_routing_number | 677 | 1.000 | 0.992 |
| credit_debit_card | 911 | 1.000 | 0.998 |
| date_of_birth | 1263 | 1.000 | 0.989 |
| fax_number | 681 | 1.000 | 0.873 |
| mac_address | 536 | 1.000 | 0.998 |
| ssn | 507 | 1.000 | 0.977 |
| tax_id | 263 | 1.000 | 0.947 |
| phone_number | 2471 | 0.998 | 0.965 |
| api_key | 597 | 0.998 | 0.974 |
| swift_bic | 513 | 0.998 | 0.997 |
| ipv6 | 504 | 0.998 | 1.000 |
| url | 4382 | 0.998 | 0.999 |
| certificate_license_number | 736 | 0.997 | 0.986 |
| biometric_identifier | 1072 | 0.997 | 1.000 |
| vehicle_identifier | 1003 | 0.997 | 0.997 |
| health_plan_beneficiary_number | 643 | 0.997 | 0.984 |
| ipv4 | 932 | 0.996 | 0.998 |
| medical_record_number | 694 | 0.994 | 0.986 |
| email | 4982 | 0.994 | 0.998 |
| account_number | 954 | 0.993 | 0.968 |
| employee_id | 1047 | 0.992 | 0.996 |
| coordinate | 817 | 0.991 | 0.995 |
| country | 2848 | 0.991 | 0.988 |
| license_plate | 729 | 0.990 | 0.997 |
| device_identifier | 502 | 0.990 | 0.963 |
| customer_id | 1673 | 0.987 | 0.988 |
| unique_id | 235 | 0.983 | 0.863 |
| national_id | 315 | 0.981 | 0.966 |
| gender | 449 | 0.980 | 0.998 |
| county | 597 | 0.978 | 0.988 |
| street_address | 1663 | 0.975 | 0.997 |
| last_name | 4413 | 0.975 | 0.985 |
| date_time | 1398 | 0.974 | 0.988 |
| password | 812 | 0.972 | 0.993 |
| first_name | 5961 | 0.969 | 0.982 |
| language | 634 | 0.968 | 0.957 |
| company_name | 8451 | 0.967 | 0.993 |
| state | 1881 | 0.964 | 0.938 |
| pin | 580 | 0.957 | 0.983 |
| postcode | 842 | 0.956 | 0.991 |
| city | 1941 | 0.956 | 0.931 |
| http_cookie | 571 | 0.954 | 0.998 |
| date | 7608 | 0.951 | 0.997 |
| user_name | 1300 | 0.946 | 0.981 |
| sexuality | 228 | 0.939 | 1.000 |
| cvv | 351 | 0.934 | 0.998 |
| religious_belief | 498 | 0.934 | 0.977 |
| race_ethnicity | 733 | 0.932 | 0.930 |
| employment_status | 716 | 0.920 | 0.992 |
| time | 2134 | 0.910 | 0.997 |
| blood_type | 475 | 0.907 | 1.000 |
| education_level | 1032 | 0.892 | 0.999 |
| political_view | 396 | 0.879 | 0.962 |
| age | 466 | 0.785 | 0.996 |
| occupation | 3153 | 0.480 | 0.991 |

## Slice: locale

| Value | Docs | Detection recall | Char precision |
| --- | ---: | ---: | ---: |
| intl | 4957 | 0.954 | 0.981 |
| us | 4958 | 0.951 | 0.982 |

## Slice: document_format

| Value | Docs | Detection recall | Char precision |
| --- | ---: | ---: | ---: |
| structured | 4794 | 0.940 | 0.977 |
| unstructured | 5121 | 0.969 | 0.987 |

## Slice: domain

| Value | Docs | Detection recall | Char precision |
| --- | ---: | ---: | ---: |
| Agriculture | 248 | 0.965 | 0.988 |
| Automotive | 354 | 0.964 | 0.986 |
| Biotechnology | 326 | 0.958 | 0.987 |
| Chemicals | 194 | 0.973 | 0.990 |
| Civil Rights | 364 | 0.939 | 0.975 |
| Construction | 376 | 0.962 | 0.974 |
| Consumer Goods | 248 | 0.959 | 0.986 |
| Cybersecurity | 384 | 0.952 | 0.982 |
| Ecommerce | 346 | 0.965 | 0.982 |
| Education | 310 | 0.913 | 0.966 |
| Energy | 306 | 0.976 | 0.994 |
| Entertainment | 342 | 0.941 | 0.979 |
| Finance | 370 | 0.959 | 0.968 |
| Government | 336 | 0.949 | 0.971 |
| Healthcare | 370 | 0.944 | 0.981 |
| Hospitality | 306 | 0.961 | 0.981 |
| Identity Management | 380 | 0.972 | 0.987 |
| Identity Verification Services | 350 | 0.966 | 0.983 |
| Insurance | 316 | 0.945 | 0.985 |
| Legal | 341 | 0.942 | 0.979 |
| Logistics | 352 | 0.960 | 0.988 |
| Manufacturing | 230 | 0.953 | 0.989 |
| Media | 308 | 0.919 | 0.979 |
| Non-Profit | 360 | 0.934 | 0.983 |
| Pharmaceuticals | 276 | 0.960 | 0.975 |
| Real Estate | 356 | 0.957 | 0.985 |
| Retail | 310 | 0.959 | 0.977 |
| Technology | 423 | 0.949 | 0.983 |
| Telecommunications | 381 | 0.965 | 0.985 |
| Transportation | 352 | 0.960 | 0.986 |

## Slice: value seen in training

An entity is *seen* when its value (case/whitespace-insensitive) occurs as a PII span in
the training split. In production almost every value is unseen.

| Group | Entities | Detection recall | Label-mix adjusted |
| --- | ---: | ---: | ---: |
| seen | 45382 | 0.936 | 0.929 |
| unseen | 36388 | 0.973 | 0.885 |

Unseen share of entities: 0.445. The raw recalls mix different
labels (reused values are mostly names, companies and dates; unseen ones mostly IDs).
The adjusted column weights both groups' per-label recall by each label's total support,
over the 40 labels with at least 20 entities per group
(0.875 of entities). **Memorisation gap** (adjusted seen - unseen): **+0.044**.

Per label (labels with at least 50 seen and 50 unseen entities, largest recall gap first):

| Label | Seen | Seen recall | Unseen | Unseen recall | Gap |
| --- | ---: | ---: | ---: | ---: | ---: |
| occupation | 2904 | 0.505 | 249 | 0.193 | +0.312 |
| date | 7270 | 0.958 | 338 | 0.805 | +0.154 |
| time | 1959 | 0.920 | 175 | 0.794 | +0.126 |
| first_name | 5438 | 0.974 | 523 | 0.925 | +0.048 |
| company_name | 5623 | 0.982 | 2828 | 0.935 | +0.047 |
| city | 1695 | 0.962 | 246 | 0.915 | +0.047 |
| last_name | 3455 | 0.981 | 958 | 0.951 | +0.030 |
| street_address | 521 | 0.987 | 1142 | 0.970 | +0.016 |
| device_identifier | 91 | 1.000 | 411 | 0.988 | +0.012 |
| user_name | 246 | 0.955 | 1054 | 0.944 | +0.011 |
| coordinate | 245 | 0.996 | 572 | 0.990 | +0.006 |
| employee_id | 566 | 0.995 | 481 | 0.990 | +0.005 |
| health_plan_beneficiary_number | 147 | 1.000 | 496 | 0.996 | +0.004 |
| biometric_identifier | 191 | 1.000 | 881 | 0.997 | +0.003 |
| postcode | 311 | 0.958 | 531 | 0.955 | +0.003 |
| ipv6 | 177 | 1.000 | 327 | 0.997 | +0.003 |
| certificate_license_number | 71 | 1.000 | 665 | 0.997 | +0.003 |
| url | 993 | 1.000 | 3389 | 0.997 | +0.003 |
| api_key | 62 | 1.000 | 535 | 0.998 | +0.002 |
| phone_number | 187 | 1.000 | 2284 | 0.998 | +0.002 |
| password | 471 | 0.972 | 341 | 0.971 | +0.002 |
| credit_debit_card | 166 | 1.000 | 745 | 1.000 | +0.000 |
| date_of_birth | 308 | 1.000 | 955 | 1.000 | +0.000 |
| mac_address | 176 | 1.000 | 360 | 1.000 | +0.000 |
| tax_id | 70 | 1.000 | 193 | 1.000 | +0.000 |
| medical_record_number | 157 | 0.994 | 537 | 0.994 | -0.001 |
| customer_id | 252 | 0.984 | 1421 | 0.987 | -0.003 |
| account_number | 105 | 0.981 | 849 | 0.994 | -0.013 |
| http_cookie | 130 | 0.938 | 441 | 0.959 | -0.021 |
| date_time | 50 | 0.640 | 1348 | 0.986 | -0.346 |

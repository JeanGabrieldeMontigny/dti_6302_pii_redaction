# e3_dilated_bigru_best_decode on validation

| Metric | Value |
| --- | ---: |
| n_docs | 9915 |
| n_entities | 81770 |
| detection_recall | 0.9855 |
| char_precision | 0.8835 |
| char_recall | 0.9913 |
| type_macro_f1 | 0.9796 |
| type_accuracy | 0.9838 |
| ms_per_doc | 8.7315 |

## Per label

| Label | Support | Detection recall | Type F1 |
| --- | ---: | ---: | ---: |
| api_key | 597 | 1.000 | 0.981 |
| bank_routing_number | 677 | 1.000 | 0.996 |
| biometric_identifier | 1072 | 1.000 | 0.997 |
| certificate_license_number | 736 | 1.000 | 0.990 |
| date_of_birth | 1263 | 1.000 | 0.987 |
| device_identifier | 502 | 1.000 | 0.975 |
| employee_id | 1047 | 1.000 | 0.989 |
| fax_number | 681 | 1.000 | 0.898 |
| gender | 449 | 1.000 | 0.989 |
| health_plan_beneficiary_number | 643 | 1.000 | 0.990 |
| ipv4 | 932 | 1.000 | 0.998 |
| license_plate | 729 | 1.000 | 0.992 |
| mac_address | 536 | 1.000 | 1.000 |
| phone_number | 2471 | 1.000 | 0.971 |
| pin | 580 | 1.000 | 0.966 |
| ssn | 507 | 1.000 | 0.985 |
| swift_bic | 513 | 1.000 | 0.998 |
| vehicle_identifier | 1003 | 1.000 | 0.996 |
| account_number | 954 | 0.999 | 0.982 |
| credit_debit_card | 911 | 0.999 | 0.996 |
| medical_record_number | 694 | 0.999 | 0.983 |
| url | 4382 | 0.998 | 0.999 |
| ipv6 | 504 | 0.998 | 1.000 |
| customer_id | 1673 | 0.998 | 0.988 |
| coordinate | 817 | 0.998 | 0.994 |
| tax_id | 263 | 0.996 | 0.952 |
| country | 2848 | 0.996 | 0.988 |
| last_name | 4413 | 0.995 | 0.983 |
| email | 4982 | 0.994 | 0.999 |
| first_name | 5961 | 0.993 | 0.978 |
| postcode | 842 | 0.993 | 0.990 |
| city | 1941 | 0.992 | 0.934 |
| county | 597 | 0.992 | 0.987 |
| unique_id | 235 | 0.991 | 0.897 |
| cvv | 351 | 0.991 | 0.993 |
| company_name | 8451 | 0.990 | 0.990 |
| blood_type | 475 | 0.989 | 0.998 |
| state | 1881 | 0.989 | 0.934 |
| date_time | 1398 | 0.987 | 0.985 |
| race_ethnicity | 733 | 0.986 | 0.917 |
| date | 7608 | 0.986 | 0.993 |
| religious_belief | 498 | 0.986 | 0.964 |
| street_address | 1663 | 0.984 | 0.993 |
| http_cookie | 571 | 0.984 | 0.994 |
| language | 634 | 0.984 | 0.961 |
| national_id | 315 | 0.984 | 0.982 |
| user_name | 1300 | 0.982 | 0.979 |
| password | 812 | 0.982 | 0.993 |
| employment_status | 716 | 0.980 | 0.977 |
| sexuality | 228 | 0.965 | 0.984 |
| political_view | 396 | 0.965 | 0.950 |
| time | 2134 | 0.960 | 0.987 |
| education_level | 1032 | 0.935 | 0.992 |
| age | 466 | 0.931 | 0.984 |
| occupation | 3153 | 0.849 | 0.981 |

## Slice: locale

| Value | Docs | Detection recall | Char precision |
| --- | ---: | ---: | ---: |
| intl | 4957 | 0.985 | 0.885 |
| us | 4958 | 0.986 | 0.882 |

## Slice: document_format

| Value | Docs | Detection recall | Char precision |
| --- | ---: | ---: | ---: |
| structured | 4794 | 0.981 | 0.852 |
| unstructured | 5121 | 0.991 | 0.926 |

## Slice: domain

| Value | Docs | Detection recall | Char precision |
| --- | ---: | ---: | ---: |
| Agriculture | 248 | 0.991 | 0.904 |
| Automotive | 354 | 0.985 | 0.886 |
| Biotechnology | 326 | 0.989 | 0.909 |
| Chemicals | 194 | 0.992 | 0.910 |
| Civil Rights | 364 | 0.986 | 0.830 |
| Construction | 376 | 0.992 | 0.888 |
| Consumer Goods | 248 | 0.988 | 0.900 |
| Cybersecurity | 384 | 0.983 | 0.914 |
| Ecommerce | 346 | 0.988 | 0.881 |
| Education | 310 | 0.965 | 0.791 |
| Energy | 306 | 0.995 | 0.946 |
| Entertainment | 342 | 0.985 | 0.869 |
| Finance | 370 | 0.989 | 0.845 |
| Government | 336 | 0.983 | 0.870 |
| Healthcare | 370 | 0.981 | 0.822 |
| Hospitality | 306 | 0.984 | 0.899 |
| Identity Management | 380 | 0.993 | 0.886 |
| Identity Verification Services | 350 | 0.988 | 0.852 |
| Insurance | 316 | 0.983 | 0.874 |
| Legal | 341 | 0.984 | 0.863 |
| Logistics | 352 | 0.989 | 0.917 |
| Manufacturing | 230 | 0.987 | 0.925 |
| Media | 308 | 0.971 | 0.885 |
| Non-Profit | 360 | 0.979 | 0.886 |
| Pharmaceuticals | 276 | 0.988 | 0.871 |
| Real Estate | 356 | 0.985 | 0.860 |
| Retail | 310 | 0.992 | 0.881 |
| Technology | 423 | 0.985 | 0.915 |
| Telecommunications | 381 | 0.989 | 0.911 |
| Transportation | 352 | 0.988 | 0.883 |

## Slice: value seen in training

An entity is *seen* when its value (case/whitespace-insensitive) occurs as a PII span in
the training split. In production almost every value is unseen.

| Group | Entities | Detection recall | Label-mix adjusted |
| --- | ---: | ---: | ---: |
| seen | 45382 | 0.984 | 0.968 |
| unseen | 36388 | 0.988 | 0.934 |

Unseen share of entities: 0.445. The raw recalls mix different
labels (reused values are mostly names, companies and dates; unseen ones mostly IDs).
The adjusted column weights both groups' per-label recall by each label's total support,
over the 40 labels with at least 20 entities per group
(0.875 of entities). **Memorisation gap** (adjusted seen - unseen): **+0.034**.

Per label (labels with at least 50 seen and 50 unseen entities, largest recall gap first):

| Label | Seen | Seen recall | Unseen | Unseen recall | Gap |
| --- | ---: | ---: | ---: | ---: | ---: |
| occupation | 2904 | 0.875 | 249 | 0.554 | +0.320 |
| date | 7270 | 0.991 | 338 | 0.891 | +0.100 |
| time | 1959 | 0.968 | 175 | 0.869 | +0.100 |
| company_name | 5623 | 0.997 | 2828 | 0.978 | +0.019 |
| city | 1695 | 0.994 | 246 | 0.976 | +0.018 |
| first_name | 5438 | 0.994 | 523 | 0.979 | +0.015 |
| user_name | 246 | 0.992 | 1054 | 0.979 | +0.013 |
| last_name | 3455 | 0.997 | 958 | 0.985 | +0.012 |
| street_address | 521 | 0.992 | 1142 | 0.981 | +0.012 |
| tax_id | 70 | 1.000 | 193 | 0.995 | +0.005 |
| password | 471 | 0.983 | 341 | 0.979 | +0.004 |
| coordinate | 245 | 1.000 | 572 | 0.997 | +0.003 |
| url | 993 | 1.000 | 3389 | 0.998 | +0.002 |
| credit_debit_card | 166 | 1.000 | 745 | 0.999 | +0.001 |
| api_key | 62 | 1.000 | 535 | 1.000 | +0.000 |
| biometric_identifier | 191 | 1.000 | 881 | 1.000 | +0.000 |
| certificate_license_number | 71 | 1.000 | 665 | 1.000 | +0.000 |
| date_of_birth | 308 | 1.000 | 955 | 1.000 | +0.000 |
| device_identifier | 91 | 1.000 | 411 | 1.000 | +0.000 |
| employee_id | 566 | 1.000 | 481 | 1.000 | +0.000 |
| health_plan_beneficiary_number | 147 | 1.000 | 496 | 1.000 | +0.000 |
| mac_address | 176 | 1.000 | 360 | 1.000 | +0.000 |
| phone_number | 187 | 1.000 | 2284 | 1.000 | +0.000 |
| customer_id | 252 | 0.996 | 1421 | 0.998 | -0.002 |
| ipv6 | 177 | 0.994 | 327 | 1.000 | -0.006 |
| medical_record_number | 157 | 0.994 | 537 | 1.000 | -0.006 |
| account_number | 105 | 0.990 | 849 | 1.000 | -0.010 |
| postcode | 311 | 0.984 | 531 | 0.998 | -0.014 |
| http_cookie | 130 | 0.954 | 441 | 0.993 | -0.039 |
| date_time | 50 | 0.900 | 1348 | 0.990 | -0.090 |

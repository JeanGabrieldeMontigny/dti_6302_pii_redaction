# e4_dilated_cnn_recall_best_decode on validation

| Metric | Value |
| --- | ---: |
| n_docs | 9915 |
| n_entities | 81770 |
| detection_recall | 0.9846 |
| char_precision | 0.8594 |
| char_recall | 0.9919 |
| type_macro_f1 | 0.9787 |
| type_accuracy | 0.9830 |
| ms_per_doc | 4.9391 |

## Per label

| Label | Support | Detection recall | Type F1 |
| --- | ---: | ---: | ---: |
| api_key | 597 | 1.000 | 0.982 |
| bank_routing_number | 677 | 1.000 | 0.996 |
| biometric_identifier | 1072 | 1.000 | 0.997 |
| certificate_license_number | 736 | 1.000 | 0.982 |
| credit_debit_card | 911 | 1.000 | 0.998 |
| date_of_birth | 1263 | 1.000 | 0.988 |
| device_identifier | 502 | 1.000 | 0.961 |
| employee_id | 1047 | 1.000 | 0.997 |
| fax_number | 681 | 1.000 | 0.881 |
| gender | 449 | 1.000 | 0.996 |
| health_plan_beneficiary_number | 643 | 1.000 | 0.988 |
| ipv4 | 932 | 1.000 | 0.999 |
| ipv6 | 504 | 1.000 | 0.999 |
| mac_address | 536 | 1.000 | 0.999 |
| medical_record_number | 694 | 1.000 | 0.989 |
| phone_number | 2471 | 1.000 | 0.967 |
| ssn | 507 | 1.000 | 0.982 |
| swift_bic | 513 | 1.000 | 0.994 |
| vehicle_identifier | 1003 | 0.999 | 0.996 |
| account_number | 954 | 0.999 | 0.980 |
| url | 4382 | 0.999 | 0.999 |
| coordinate | 817 | 0.998 | 0.996 |
| license_plate | 729 | 0.997 | 0.994 |
| pin | 580 | 0.997 | 0.979 |
| tax_id | 263 | 0.996 | 0.955 |
| country | 2848 | 0.995 | 0.987 |
| customer_id | 1673 | 0.995 | 0.989 |
| email | 4982 | 0.993 | 0.999 |
| first_name | 5961 | 0.991 | 0.977 |
| national_id | 315 | 0.990 | 0.968 |
| company_name | 8451 | 0.990 | 0.986 |
| county | 597 | 0.990 | 0.986 |
| last_name | 4413 | 0.990 | 0.979 |
| blood_type | 475 | 0.989 | 0.999 |
| date | 7608 | 0.988 | 0.993 |
| religious_belief | 498 | 0.988 | 0.971 |
| date_time | 1398 | 0.988 | 0.985 |
| unique_id | 235 | 0.987 | 0.851 |
| city | 1941 | 0.987 | 0.930 |
| street_address | 1663 | 0.987 | 0.995 |
| employment_status | 716 | 0.986 | 0.980 |
| postcode | 842 | 0.986 | 0.990 |
| password | 812 | 0.985 | 0.991 |
| state | 1881 | 0.983 | 0.939 |
| language | 634 | 0.983 | 0.960 |
| cvv | 351 | 0.980 | 0.994 |
| http_cookie | 571 | 0.979 | 0.993 |
| race_ethnicity | 733 | 0.973 | 0.918 |
| time | 2134 | 0.972 | 0.989 |
| user_name | 1300 | 0.972 | 0.981 |
| sexuality | 228 | 0.956 | 0.995 |
| political_view | 396 | 0.955 | 0.957 |
| age | 466 | 0.951 | 0.983 |
| education_level | 1032 | 0.934 | 0.987 |
| occupation | 3153 | 0.840 | 0.982 |

## Slice: locale

| Value | Docs | Detection recall | Char precision |
| --- | ---: | ---: | ---: |
| intl | 4957 | 0.985 | 0.862 |
| us | 4958 | 0.984 | 0.856 |

## Slice: document_format

| Value | Docs | Detection recall | Char precision |
| --- | ---: | ---: | ---: |
| structured | 4794 | 0.980 | 0.821 |
| unstructured | 5121 | 0.990 | 0.912 |

## Slice: domain

| Value | Docs | Detection recall | Char precision |
| --- | ---: | ---: | ---: |
| Agriculture | 248 | 0.994 | 0.877 |
| Automotive | 354 | 0.983 | 0.854 |
| Biotechnology | 326 | 0.989 | 0.892 |
| Chemicals | 194 | 0.988 | 0.885 |
| Civil Rights | 364 | 0.980 | 0.818 |
| Construction | 376 | 0.991 | 0.870 |
| Consumer Goods | 248 | 0.992 | 0.875 |
| Cybersecurity | 384 | 0.983 | 0.912 |
| Ecommerce | 346 | 0.987 | 0.857 |
| Education | 310 | 0.967 | 0.759 |
| Energy | 306 | 0.996 | 0.930 |
| Entertainment | 342 | 0.983 | 0.851 |
| Finance | 370 | 0.989 | 0.828 |
| Government | 336 | 0.982 | 0.831 |
| Healthcare | 370 | 0.982 | 0.773 |
| Hospitality | 306 | 0.982 | 0.863 |
| Identity Management | 380 | 0.992 | 0.862 |
| Identity Verification Services | 350 | 0.984 | 0.828 |
| Insurance | 316 | 0.983 | 0.823 |
| Legal | 341 | 0.979 | 0.823 |
| Logistics | 352 | 0.985 | 0.892 |
| Manufacturing | 230 | 0.985 | 0.895 |
| Media | 308 | 0.974 | 0.866 |
| Non-Profit | 360 | 0.980 | 0.876 |
| Pharmaceuticals | 276 | 0.989 | 0.850 |
| Real Estate | 356 | 0.983 | 0.828 |
| Retail | 310 | 0.992 | 0.856 |
| Technology | 423 | 0.983 | 0.906 |
| Telecommunications | 381 | 0.987 | 0.880 |
| Transportation | 352 | 0.985 | 0.849 |

## Slice: value seen in training

An entity is *seen* when its value (case/whitespace-insensitive) occurs as a PII span in
the training split. In production almost every value is unseen.

| Group | Entities | Detection recall | Label-mix adjusted |
| --- | ---: | ---: | ---: |
| seen | 45382 | 0.983 | 0.966 |
| unseen | 36388 | 0.987 | 0.937 |

Unseen share of entities: 0.445. The raw recalls mix different
labels (reused values are mostly names, companies and dates; unseen ones mostly IDs).
The adjusted column weights both groups' per-label recall by each label's total support,
over the 40 labels with at least 20 entities per group
(0.875 of entities). **Memorisation gap** (adjusted seen - unseen): **+0.029**.

Per label (labels with at least 50 seen and 50 unseen entities, largest recall gap first):

| Label | Seen | Seen recall | Unseen | Unseen recall | Gap |
| --- | ---: | ---: | ---: | ---: | ---: |
| occupation | 2904 | 0.864 | 249 | 0.558 | +0.306 |
| time | 1959 | 0.981 | 175 | 0.880 | +0.101 |
| date | 7270 | 0.992 | 338 | 0.911 | +0.081 |
| user_name | 246 | 1.000 | 1054 | 0.965 | +0.035 |
| company_name | 5623 | 0.997 | 2828 | 0.977 | +0.021 |
| last_name | 3455 | 0.994 | 958 | 0.975 | +0.019 |
| password | 471 | 0.992 | 341 | 0.977 | +0.015 |
| first_name | 5438 | 0.992 | 523 | 0.977 | +0.015 |
| postcode | 311 | 0.994 | 531 | 0.981 | +0.012 |
| street_address | 521 | 0.994 | 1142 | 0.983 | +0.011 |
| city | 1695 | 0.988 | 246 | 0.980 | +0.009 |
| tax_id | 70 | 1.000 | 193 | 0.995 | +0.005 |
| coordinate | 245 | 1.000 | 572 | 0.997 | +0.003 |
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
| customer_id | 252 | 0.992 | 1421 | 0.996 | -0.004 |
| account_number | 105 | 0.990 | 849 | 1.000 | -0.010 |
| http_cookie | 130 | 0.946 | 441 | 0.989 | -0.043 |
| date_time | 50 | 0.900 | 1348 | 0.991 | -0.091 |

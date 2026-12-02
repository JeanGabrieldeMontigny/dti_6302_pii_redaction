# e1_small_cnn_subset on validation

| Metric | Value |
| --- | ---: |
| n_docs | 9915 |
| n_entities | 81770 |
| detection_recall | 0.5594 |
| char_precision | 0.9413 |
| char_recall | 0.8091 |
| type_macro_f1 | 0.6018 |
| type_accuracy | 0.7837 |
| ms_per_doc | 0.9950 |

## Per label

| Label | Support | Detection recall | Type F1 |
| --- | ---: | ---: | ---: |
| date_of_birth | 1263 | 1.000 | 0.932 |
| ssn | 507 | 1.000 | 0.813 |
| credit_debit_card | 911 | 0.997 | 0.890 |
| mac_address | 536 | 0.994 | 0.997 |
| bank_routing_number | 677 | 0.994 | 0.813 |
| biometric_identifier | 1072 | 0.993 | 0.869 |
| vehicle_identifier | 1003 | 0.988 | 0.924 |
| phone_number | 2471 | 0.987 | 0.794 |
| fax_number | 681 | 0.984 | 0.000 |
| date_time | 1398 | 0.975 | 0.970 |
| ipv6 | 504 | 0.964 | 0.996 |
| health_plan_beneficiary_number | 643 | 0.961 | 0.564 |
| account_number | 954 | 0.960 | 0.454 |
| tax_id | 263 | 0.954 | 0.000 |
| medical_record_number | 694 | 0.950 | 0.409 |
| device_identifier | 502 | 0.942 | 0.612 |
| customer_id | 1673 | 0.942 | 0.678 |
| unique_id | 235 | 0.928 | 0.000 |
| date | 7608 | 0.893 | 0.974 |
| employee_id | 1047 | 0.882 | 0.779 |
| api_key | 597 | 0.866 | 0.779 |
| national_id | 315 | 0.860 | 0.000 |
| pin | 580 | 0.853 | 0.785 |
| swift_bic | 513 | 0.823 | 0.915 |
| ipv4 | 932 | 0.804 | 0.993 |
| postcode | 842 | 0.797 | 0.840 |
| license_plate | 729 | 0.748 | 0.519 |
| certificate_license_number | 736 | 0.743 | 0.235 |
| time | 2134 | 0.736 | 0.981 |
| cvv | 351 | 0.729 | 0.984 |
| password | 812 | 0.634 | 0.719 |
| coordinate | 817 | 0.614 | 0.989 |
| country | 2848 | 0.570 | 0.725 |
| email | 4982 | 0.478 | 0.975 |
| state | 1881 | 0.456 | 0.341 |
| age | 466 | 0.427 | 0.832 |
| first_name | 5961 | 0.421 | 0.592 |
| http_cookie | 571 | 0.410 | 0.838 |
| last_name | 4413 | 0.387 | 0.461 |
| url | 4382 | 0.367 | 0.989 |
| language | 634 | 0.364 | 0.263 |
| user_name | 1300 | 0.359 | 0.627 |
| city | 1941 | 0.351 | 0.297 |
| county | 597 | 0.325 | 0.357 |
| blood_type | 475 | 0.274 | 0.667 |
| company_name | 8451 | 0.246 | 0.669 |
| street_address | 1663 | 0.161 | 0.656 |
| race_ethnicity | 733 | 0.147 | 0.000 |
| religious_belief | 498 | 0.098 | 0.000 |
| political_view | 396 | 0.045 | 0.000 |
| gender | 449 | 0.007 | 0.000 |
| employment_status | 716 | 0.003 | 1.000 |
| occupation | 3153 | 0.002 | 0.000 |
| education_level | 1032 | 0.001 | 0.000 |
| sexuality | 228 | 0.000 | - |

## Slice: locale

| Value | Docs | Detection recall | Char precision |
| --- | ---: | ---: | ---: |
| intl | 4957 | 0.569 | 0.942 |
| us | 4958 | 0.549 | 0.940 |

## Slice: document_format

| Value | Docs | Detection recall | Char precision |
| --- | ---: | ---: | ---: |
| structured | 4794 | 0.551 | 0.920 |
| unstructured | 5121 | 0.570 | 0.968 |

## Slice: domain

| Value | Docs | Detection recall | Char precision |
| --- | ---: | ---: | ---: |
| Agriculture | 248 | 0.558 | 0.945 |
| Automotive | 354 | 0.686 | 0.933 |
| Biotechnology | 326 | 0.543 | 0.948 |
| Chemicals | 194 | 0.558 | 0.903 |
| Civil Rights | 364 | 0.414 | 0.937 |
| Construction | 376 | 0.537 | 0.941 |
| Consumer Goods | 248 | 0.558 | 0.924 |
| Cybersecurity | 384 | 0.655 | 0.935 |
| Ecommerce | 346 | 0.611 | 0.924 |
| Education | 310 | 0.398 | 0.940 |
| Energy | 306 | 0.558 | 0.961 |
| Entertainment | 342 | 0.450 | 0.926 |
| Finance | 370 | 0.632 | 0.954 |
| Government | 336 | 0.544 | 0.936 |
| Healthcare | 370 | 0.604 | 0.914 |
| Hospitality | 306 | 0.633 | 0.944 |
| Identity Management | 380 | 0.632 | 0.952 |
| Identity Verification Services | 350 | 0.627 | 0.956 |
| Insurance | 316 | 0.600 | 0.959 |
| Legal | 341 | 0.486 | 0.952 |
| Logistics | 352 | 0.507 | 0.940 |
| Manufacturing | 230 | 0.521 | 0.952 |
| Media | 308 | 0.479 | 0.916 |
| Non-Profit | 360 | 0.496 | 0.945 |
| Pharmaceuticals | 276 | 0.581 | 0.929 |
| Real Estate | 356 | 0.502 | 0.954 |
| Retail | 310 | 0.608 | 0.950 |
| Technology | 423 | 0.645 | 0.947 |
| Telecommunications | 381 | 0.705 | 0.956 |
| Transportation | 352 | 0.611 | 0.955 |

## Slice: value seen in training

An entity is *seen* when its value (case/whitespace-insensitive) occurs as a PII span in
the training split. In production almost every value is unseen.

| Group | Entities | Detection recall | Label-mix adjusted |
| --- | ---: | ---: | ---: |
| seen | 45382 | 0.479 | 0.550 |
| unseen | 36388 | 0.660 | 0.518 |

Unseen share of entities: 0.445. The raw recalls mix different
labels (reused values are mostly names, companies and dates; unseen ones mostly IDs).
The adjusted column weights both groups' per-label recall by each label's total support,
over the 40 labels with at least 20 entities per group
(0.875 of entities). **Memorisation gap** (adjusted seen - unseen): **+0.032**.

Per label (labels with at least 50 seen and 50 unseen entities, largest recall gap first):

| Label | Seen | Seen recall | Unseen | Unseen recall | Gap |
| --- | ---: | ---: | ---: | ---: | ---: |
| time | 1959 | 0.757 | 175 | 0.503 | +0.254 |
| url | 993 | 0.525 | 3389 | 0.321 | +0.204 |
| date | 7270 | 0.901 | 338 | 0.725 | +0.176 |
| last_name | 3455 | 0.422 | 958 | 0.263 | +0.159 |
| coordinate | 245 | 0.686 | 572 | 0.584 | +0.102 |
| user_name | 246 | 0.435 | 1054 | 0.342 | +0.093 |
| city | 1695 | 0.363 | 246 | 0.272 | +0.090 |
| http_cookie | 130 | 0.477 | 441 | 0.390 | +0.087 |
| employee_id | 566 | 0.919 | 481 | 0.838 | +0.081 |
| company_name | 5623 | 0.263 | 2828 | 0.210 | +0.053 |
| health_plan_beneficiary_number | 147 | 1.000 | 496 | 0.950 | +0.050 |
| customer_id | 252 | 0.980 | 1421 | 0.935 | +0.045 |
| device_identifier | 91 | 0.978 | 411 | 0.934 | +0.044 |
| tax_id | 70 | 0.986 | 193 | 0.943 | +0.043 |
| medical_record_number | 157 | 0.981 | 537 | 0.940 | +0.040 |
| mac_address | 176 | 1.000 | 360 | 0.992 | +0.008 |
| biometric_identifier | 191 | 1.000 | 881 | 0.992 | +0.008 |
| credit_debit_card | 166 | 1.000 | 745 | 0.996 | +0.004 |
| ipv6 | 177 | 0.966 | 327 | 0.963 | +0.003 |
| account_number | 105 | 0.962 | 849 | 0.960 | +0.002 |
| date_of_birth | 308 | 1.000 | 955 | 1.000 | +0.000 |
| occupation | 2904 | 0.002 | 249 | 0.004 | -0.002 |
| phone_number | 187 | 0.973 | 2284 | 0.988 | -0.014 |
| first_name | 5438 | 0.419 | 523 | 0.440 | -0.021 |
| street_address | 521 | 0.115 | 1142 | 0.182 | -0.067 |
| postcode | 311 | 0.746 | 531 | 0.827 | -0.081 |
| api_key | 62 | 0.710 | 535 | 0.884 | -0.174 |
| password | 471 | 0.558 | 341 | 0.739 | -0.181 |
| certificate_license_number | 71 | 0.423 | 665 | 0.777 | -0.355 |
| date_time | 50 | 0.620 | 1348 | 0.988 | -0.368 |

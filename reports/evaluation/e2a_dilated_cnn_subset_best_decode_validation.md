# e2a_dilated_cnn_subset_best_decode on validation

| Metric | Value |
| --- | ---: |
| n_docs | 9915 |
| n_entities | 81770 |
| detection_recall | 0.9476 |
| char_precision | 0.8729 |
| char_recall | 0.9730 |
| type_macro_f1 | 0.9032 |
| type_accuracy | 0.9374 |
| ms_per_doc | 7.5396 |

## Per label

| Label | Support | Detection recall | Type F1 |
| --- | ---: | ---: | ---: |
| api_key | 597 | 1.000 | 0.859 |
| bank_routing_number | 677 | 1.000 | 0.957 |
| biometric_identifier | 1072 | 1.000 | 0.989 |
| credit_debit_card | 911 | 1.000 | 0.994 |
| date_of_birth | 1263 | 1.000 | 0.987 |
| device_identifier | 502 | 1.000 | 0.791 |
| fax_number | 681 | 1.000 | 0.805 |
| health_plan_beneficiary_number | 643 | 1.000 | 0.966 |
| mac_address | 536 | 1.000 | 0.992 |
| medical_record_number | 694 | 1.000 | 0.924 |
| ssn | 507 | 1.000 | 0.956 |
| swift_bic | 513 | 1.000 | 0.964 |
| phone_number | 2471 | 1.000 | 0.943 |
| url | 4382 | 0.999 | 0.992 |
| employee_id | 1047 | 0.999 | 0.957 |
| ipv4 | 932 | 0.999 | 0.993 |
| ipv6 | 504 | 0.998 | 0.985 |
| customer_id | 1673 | 0.998 | 0.933 |
| pin | 580 | 0.997 | 0.902 |
| account_number | 954 | 0.995 | 0.936 |
| email | 4982 | 0.993 | 0.993 |
| vehicle_identifier | 1003 | 0.990 | 0.967 |
| unique_id | 235 | 0.987 | 0.463 |
| postcode | 842 | 0.987 | 0.932 |
| certificate_license_number | 736 | 0.986 | 0.951 |
| cvv | 351 | 0.980 | 0.977 |
| date_time | 1398 | 0.979 | 0.969 |
| http_cookie | 571 | 0.977 | 0.917 |
| license_plate | 729 | 0.977 | 0.957 |
| country | 2848 | 0.974 | 0.873 |
| tax_id | 263 | 0.970 | 0.723 |
| gender | 449 | 0.969 | 0.956 |
| date | 7608 | 0.969 | 0.989 |
| coordinate | 817 | 0.968 | 0.996 |
| password | 812 | 0.964 | 0.942 |
| language | 634 | 0.961 | 0.754 |
| county | 597 | 0.955 | 0.982 |
| last_name | 4413 | 0.952 | 0.932 |
| first_name | 5961 | 0.947 | 0.920 |
| company_name | 8451 | 0.945 | 0.958 |
| religious_belief | 498 | 0.936 | 0.695 |
| state | 1881 | 0.934 | 0.783 |
| time | 2134 | 0.933 | 0.976 |
| user_name | 1300 | 0.928 | 0.910 |
| national_id | 315 | 0.924 | 0.802 |
| city | 1941 | 0.920 | 0.826 |
| street_address | 1663 | 0.913 | 0.981 |
| race_ethnicity | 733 | 0.910 | 0.647 |
| age | 466 | 0.901 | 0.953 |
| education_level | 1032 | 0.897 | 0.968 |
| blood_type | 475 | 0.888 | 0.956 |
| employment_status | 716 | 0.782 | 0.936 |
| political_view | 396 | 0.737 | 0.562 |
| sexuality | 228 | 0.697 | 0.827 |
| occupation | 3153 | 0.562 | 0.876 |

## Slice: locale

| Value | Docs | Detection recall | Char precision |
| --- | ---: | ---: | ---: |
| intl | 4957 | 0.945 | 0.876 |
| us | 4958 | 0.950 | 0.869 |

## Slice: document_format

| Value | Docs | Detection recall | Char precision |
| --- | ---: | ---: | ---: |
| structured | 4794 | 0.937 | 0.843 |
| unstructured | 5121 | 0.960 | 0.913 |

## Slice: domain

| Value | Docs | Detection recall | Char precision |
| --- | ---: | ---: | ---: |
| Agriculture | 248 | 0.961 | 0.876 |
| Automotive | 354 | 0.956 | 0.870 |
| Biotechnology | 326 | 0.953 | 0.865 |
| Chemicals | 194 | 0.963 | 0.850 |
| Civil Rights | 364 | 0.920 | 0.818 |
| Construction | 376 | 0.957 | 0.867 |
| Consumer Goods | 248 | 0.950 | 0.869 |
| Cybersecurity | 384 | 0.965 | 0.901 |
| Ecommerce | 346 | 0.959 | 0.878 |
| Education | 310 | 0.915 | 0.824 |
| Energy | 306 | 0.967 | 0.920 |
| Entertainment | 342 | 0.936 | 0.855 |
| Finance | 370 | 0.959 | 0.882 |
| Government | 336 | 0.945 | 0.871 |
| Healthcare | 370 | 0.949 | 0.813 |
| Hospitality | 306 | 0.952 | 0.881 |
| Identity Management | 380 | 0.967 | 0.908 |
| Identity Verification Services | 350 | 0.956 | 0.849 |
| Insurance | 316 | 0.951 | 0.899 |
| Legal | 341 | 0.935 | 0.869 |
| Logistics | 352 | 0.953 | 0.905 |
| Manufacturing | 230 | 0.953 | 0.899 |
| Media | 308 | 0.917 | 0.851 |
| Non-Profit | 360 | 0.932 | 0.881 |
| Pharmaceuticals | 276 | 0.959 | 0.860 |
| Real Estate | 356 | 0.946 | 0.863 |
| Retail | 310 | 0.941 | 0.884 |
| Technology | 423 | 0.945 | 0.897 |
| Telecommunications | 381 | 0.965 | 0.868 |
| Transportation | 352 | 0.940 | 0.883 |

## Slice: value seen in training

An entity is *seen* when its value (case/whitespace-insensitive) occurs as a PII span in
the training split. In production almost every value is unseen.

| Group | Entities | Detection recall | Label-mix adjusted |
| --- | ---: | ---: | ---: |
| seen | 45382 | 0.930 | 0.924 |
| unseen | 36388 | 0.970 | 0.886 |

Unseen share of entities: 0.445. The raw recalls mix different
labels (reused values are mostly names, companies and dates; unseen ones mostly IDs).
The adjusted column weights both groups' per-label recall by each label's total support,
over the 40 labels with at least 20 entities per group
(0.875 of entities). **Memorisation gap** (adjusted seen - unseen): **+0.039**.

Per label (labels with at least 50 seen and 50 unseen entities, largest recall gap first):

| Label | Seen | Seen recall | Unseen | Unseen recall | Gap |
| --- | ---: | ---: | ---: | ---: | ---: |
| occupation | 2904 | 0.584 | 249 | 0.309 | +0.275 |
| date | 7270 | 0.976 | 338 | 0.817 | +0.159 |
| time | 1959 | 0.944 | 175 | 0.811 | +0.132 |
| company_name | 5623 | 0.971 | 2828 | 0.893 | +0.078 |
| tax_id | 70 | 1.000 | 193 | 0.959 | +0.041 |
| user_name | 246 | 0.959 | 1054 | 0.920 | +0.039 |
| city | 1695 | 0.925 | 246 | 0.886 | +0.039 |
| last_name | 3455 | 0.960 | 958 | 0.925 | +0.035 |
| certificate_license_number | 71 | 1.000 | 665 | 0.985 | +0.015 |
| first_name | 5438 | 0.948 | 523 | 0.941 | +0.007 |
| employee_id | 566 | 1.000 | 481 | 0.998 | +0.002 |
| url | 993 | 1.000 | 3389 | 0.999 | +0.001 |
| phone_number | 187 | 1.000 | 2284 | 1.000 | +0.000 |
| api_key | 62 | 1.000 | 535 | 1.000 | +0.000 |
| biometric_identifier | 191 | 1.000 | 881 | 1.000 | +0.000 |
| credit_debit_card | 166 | 1.000 | 745 | 1.000 | +0.000 |
| date_of_birth | 308 | 1.000 | 955 | 1.000 | +0.000 |
| device_identifier | 91 | 1.000 | 411 | 1.000 | +0.000 |
| health_plan_beneficiary_number | 147 | 1.000 | 496 | 1.000 | +0.000 |
| mac_address | 176 | 1.000 | 360 | 1.000 | +0.000 |
| medical_record_number | 157 | 1.000 | 537 | 1.000 | +0.000 |
| coordinate | 245 | 0.967 | 572 | 0.969 | -0.001 |
| customer_id | 252 | 0.996 | 1421 | 0.998 | -0.002 |
| account_number | 105 | 0.990 | 849 | 0.995 | -0.005 |
| ipv6 | 177 | 0.994 | 327 | 1.000 | -0.006 |
| password | 471 | 0.962 | 341 | 0.968 | -0.006 |
| postcode | 311 | 0.981 | 531 | 0.991 | -0.010 |
| street_address | 521 | 0.891 | 1142 | 0.924 | -0.033 |
| http_cookie | 130 | 0.938 | 441 | 0.989 | -0.050 |
| date_time | 50 | 0.660 | 1348 | 0.990 | -0.330 |

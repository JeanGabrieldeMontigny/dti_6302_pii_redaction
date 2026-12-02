# e2a_dilated_cnn_subset on validation

| Metric | Value |
| --- | ---: |
| n_docs | 9915 |
| n_entities | 81770 |
| detection_recall | 0.8523 |
| char_precision | 0.9727 |
| char_recall | 0.9330 |
| type_macro_f1 | 0.9221 |
| type_accuracy | 0.9568 |
| ms_per_doc | 7.5194 |

## Per label

| Label | Support | Detection recall | Type F1 |
| --- | ---: | ---: | ---: |
| date_of_birth | 1263 | 0.999 | 0.987 |
| fax_number | 681 | 0.999 | 0.804 |
| url | 4382 | 0.997 | 0.996 |
| credit_debit_card | 911 | 0.997 | 0.995 |
| biometric_identifier | 1072 | 0.996 | 0.991 |
| ssn | 507 | 0.996 | 0.961 |
| phone_number | 2471 | 0.996 | 0.945 |
| bank_routing_number | 677 | 0.996 | 0.963 |
| mac_address | 536 | 0.993 | 0.997 |
| email | 4982 | 0.992 | 0.996 |
| ipv6 | 504 | 0.990 | 0.990 |
| api_key | 597 | 0.985 | 0.865 |
| account_number | 954 | 0.979 | 0.945 |
| swift_bic | 513 | 0.975 | 0.983 |
| employee_id | 1047 | 0.967 | 0.963 |
| health_plan_beneficiary_number | 643 | 0.966 | 0.975 |
| date_time | 1398 | 0.966 | 0.973 |
| medical_record_number | 694 | 0.965 | 0.940 |
| customer_id | 1673 | 0.956 | 0.943 |
| ipv4 | 932 | 0.953 | 0.997 |
| certificate_license_number | 736 | 0.946 | 0.964 |
| vehicle_identifier | 1003 | 0.944 | 0.983 |
| date | 7608 | 0.937 | 0.993 |
| http_cookie | 571 | 0.930 | 0.928 |
| license_plate | 729 | 0.929 | 0.967 |
| county | 597 | 0.926 | 0.991 |
| device_identifier | 502 | 0.926 | 0.800 |
| coordinate | 817 | 0.922 | 0.996 |
| cvv | 351 | 0.917 | 0.988 |
| pin | 580 | 0.910 | 0.924 |
| password | 812 | 0.895 | 0.961 |
| postcode | 842 | 0.886 | 0.949 |
| time | 2134 | 0.886 | 0.988 |
| country | 2848 | 0.884 | 0.897 |
| tax_id | 263 | 0.878 | 0.749 |
| gender | 449 | 0.862 | 0.978 |
| national_id | 315 | 0.844 | 0.809 |
| street_address | 1663 | 0.839 | 0.989 |
| state | 1881 | 0.817 | 0.810 |
| unique_id | 235 | 0.809 | 0.402 |
| last_name | 4413 | 0.801 | 0.966 |
| language | 634 | 0.800 | 0.811 |
| company_name | 8451 | 0.794 | 0.975 |
| first_name | 5961 | 0.766 | 0.959 |
| education_level | 1032 | 0.740 | 0.990 |
| user_name | 1300 | 0.722 | 0.938 |
| blood_type | 475 | 0.722 | 0.970 |
| city | 1941 | 0.715 | 0.860 |
| age | 466 | 0.687 | 0.983 |
| race_ethnicity | 733 | 0.634 | 0.720 |
| religious_belief | 498 | 0.622 | 0.770 |
| employment_status | 716 | 0.506 | 0.973 |
| political_view | 396 | 0.432 | 0.655 |
| sexuality | 228 | 0.329 | 0.929 |
| occupation | 3153 | 0.218 | 0.940 |

## Slice: locale

| Value | Docs | Detection recall | Char precision |
| --- | ---: | ---: | ---: |
| intl | 4957 | 0.850 | 0.972 |
| us | 4958 | 0.854 | 0.973 |

## Slice: document_format

| Value | Docs | Detection recall | Char precision |
| --- | ---: | ---: | ---: |
| structured | 4794 | 0.832 | 0.966 |
| unstructured | 5121 | 0.878 | 0.981 |

## Slice: domain

| Value | Docs | Detection recall | Char precision |
| --- | ---: | ---: | ---: |
| Agriculture | 248 | 0.882 | 0.979 |
| Automotive | 354 | 0.897 | 0.972 |
| Biotechnology | 326 | 0.873 | 0.982 |
| Chemicals | 194 | 0.902 | 0.969 |
| Civil Rights | 364 | 0.789 | 0.968 |
| Construction | 376 | 0.876 | 0.960 |
| Consumer Goods | 248 | 0.847 | 0.973 |
| Cybersecurity | 384 | 0.897 | 0.962 |
| Ecommerce | 346 | 0.858 | 0.970 |
| Education | 310 | 0.788 | 0.960 |
| Energy | 306 | 0.883 | 0.988 |
| Entertainment | 342 | 0.786 | 0.970 |
| Finance | 370 | 0.904 | 0.971 |
| Government | 336 | 0.832 | 0.967 |
| Healthcare | 370 | 0.844 | 0.964 |
| Hospitality | 306 | 0.878 | 0.972 |
| Identity Management | 380 | 0.890 | 0.987 |
| Identity Verification Services | 350 | 0.892 | 0.986 |
| Insurance | 316 | 0.848 | 0.980 |
| Legal | 341 | 0.800 | 0.970 |
| Logistics | 352 | 0.825 | 0.981 |
| Manufacturing | 230 | 0.856 | 0.984 |
| Media | 308 | 0.793 | 0.970 |
| Non-Profit | 360 | 0.811 | 0.972 |
| Pharmaceuticals | 276 | 0.892 | 0.973 |
| Real Estate | 356 | 0.859 | 0.971 |
| Retail | 310 | 0.854 | 0.973 |
| Technology | 423 | 0.864 | 0.974 |
| Telecommunications | 381 | 0.908 | 0.970 |
| Transportation | 352 | 0.861 | 0.979 |

## Slice: value seen in training

An entity is *seen* when its value (case/whitespace-insensitive) occurs as a PII span in
the training split. In production almost every value is unseen.

| Group | Entities | Detection recall | Label-mix adjusted |
| --- | ---: | ---: | ---: |
| seen | 45382 | 0.802 | 0.833 |
| unseen | 36388 | 0.915 | 0.785 |

Unseen share of entities: 0.445. The raw recalls mix different
labels (reused values are mostly names, companies and dates; unseen ones mostly IDs).
The adjusted column weights both groups' per-label recall by each label's total support,
over the 40 labels with at least 20 entities per group
(0.875 of entities). **Memorisation gap** (adjusted seen - unseen): **+0.048**.

Per label (labels with at least 50 seen and 50 unseen entities, largest recall gap first):

| Label | Seen | Seen recall | Unseen | Unseen recall | Gap |
| --- | ---: | ---: | ---: | ---: | ---: |
| date | 7270 | 0.945 | 338 | 0.763 | +0.181 |
| company_name | 5623 | 0.847 | 2828 | 0.687 | +0.160 |
| occupation | 2904 | 0.230 | 249 | 0.076 | +0.154 |
| time | 1959 | 0.895 | 175 | 0.777 | +0.118 |
| last_name | 3455 | 0.820 | 958 | 0.732 | +0.089 |
| city | 1695 | 0.725 | 246 | 0.646 | +0.079 |
| user_name | 246 | 0.780 | 1054 | 0.709 | +0.072 |
| device_identifier | 91 | 0.978 | 411 | 0.915 | +0.063 |
| first_name | 5438 | 0.771 | 523 | 0.721 | +0.050 |
| employee_id | 566 | 0.973 | 481 | 0.958 | +0.015 |
| password | 471 | 0.900 | 341 | 0.889 | +0.012 |
| mac_address | 176 | 1.000 | 360 | 0.989 | +0.011 |
| biometric_identifier | 191 | 1.000 | 881 | 0.995 | +0.005 |
| date_of_birth | 308 | 1.000 | 955 | 0.999 | +0.001 |
| url | 993 | 0.997 | 3389 | 0.998 | -0.001 |
| api_key | 62 | 0.984 | 535 | 0.985 | -0.001 |
| certificate_license_number | 71 | 0.944 | 665 | 0.946 | -0.002 |
| credit_debit_card | 166 | 0.994 | 745 | 0.997 | -0.003 |
| medical_record_number | 157 | 0.962 | 537 | 0.966 | -0.005 |
| phone_number | 187 | 0.989 | 2284 | 0.996 | -0.007 |
| health_plan_beneficiary_number | 147 | 0.959 | 496 | 0.968 | -0.009 |
| http_cookie | 130 | 0.923 | 441 | 0.932 | -0.009 |
| ipv6 | 177 | 0.983 | 327 | 0.994 | -0.011 |
| customer_id | 252 | 0.937 | 1421 | 0.959 | -0.023 |
| coordinate | 245 | 0.902 | 572 | 0.930 | -0.028 |
| postcode | 311 | 0.868 | 531 | 0.896 | -0.028 |
| tax_id | 70 | 0.857 | 193 | 0.886 | -0.029 |
| account_number | 105 | 0.952 | 849 | 0.982 | -0.030 |
| street_address | 521 | 0.797 | 1142 | 0.859 | -0.062 |
| date_time | 50 | 0.620 | 1348 | 0.978 | -0.358 |

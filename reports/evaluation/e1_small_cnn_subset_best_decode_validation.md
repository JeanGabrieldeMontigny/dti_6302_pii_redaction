# e1_small_cnn_subset_best_decode on validation

| Metric | Value |
| --- | ---: |
| n_docs | 9915 |
| n_entities | 81770 |
| detection_recall | 0.7796 |
| char_precision | 0.8743 |
| char_recall | 0.8828 |
| type_macro_f1 | 0.5835 |
| type_accuracy | 0.7431 |
| ms_per_doc | 0.9684 |

## Per label

| Label | Support | Detection recall | Type F1 |
| --- | ---: | ---: | ---: |
| bank_routing_number | 677 | 1.000 | 0.812 |
| biometric_identifier | 1072 | 1.000 | 0.866 |
| credit_debit_card | 911 | 1.000 | 0.886 |
| date_of_birth | 1263 | 1.000 | 0.932 |
| device_identifier | 502 | 1.000 | 0.613 |
| ssn | 507 | 1.000 | 0.810 |
| swift_bic | 513 | 1.000 | 0.907 |
| unique_id | 235 | 1.000 | 0.000 |
| vehicle_identifier | 1003 | 1.000 | 0.911 |
| customer_id | 1673 | 0.999 | 0.682 |
| ipv6 | 504 | 0.998 | 0.994 |
| health_plan_beneficiary_number | 643 | 0.997 | 0.568 |
| mac_address | 536 | 0.994 | 0.997 |
| fax_number | 681 | 0.991 | 0.000 |
| phone_number | 2471 | 0.991 | 0.791 |
| employee_id | 1047 | 0.990 | 0.792 |
| email | 4982 | 0.987 | 0.943 |
| medical_record_number | 694 | 0.986 | 0.419 |
| api_key | 597 | 0.985 | 0.784 |
| account_number | 954 | 0.981 | 0.450 |
| date_time | 1398 | 0.978 | 0.969 |
| pin | 580 | 0.978 | 0.744 |
| tax_id | 263 | 0.970 | 0.000 |
| date | 7608 | 0.951 | 0.968 |
| ipv4 | 932 | 0.947 | 0.990 |
| postcode | 842 | 0.938 | 0.832 |
| certificate_license_number | 736 | 0.931 | 0.435 |
| cvv | 351 | 0.920 | 0.973 |
| url | 4382 | 0.907 | 0.971 |
| national_id | 315 | 0.895 | 0.000 |
| user_name | 1300 | 0.881 | 0.496 |
| password | 812 | 0.869 | 0.672 |
| language | 634 | 0.868 | 0.247 |
| last_name | 4413 | 0.812 | 0.405 |
| country | 2848 | 0.811 | 0.632 |
| first_name | 5961 | 0.803 | 0.561 |
| license_plate | 729 | 0.802 | 0.538 |
| time | 2134 | 0.800 | 0.973 |
| http_cookie | 571 | 0.788 | 0.871 |
| state | 1881 | 0.779 | 0.267 |
| city | 1941 | 0.730 | 0.253 |
| coordinate | 817 | 0.634 | 0.987 |
| age | 466 | 0.609 | 0.781 |
| county | 597 | 0.591 | 0.261 |
| company_name | 8451 | 0.563 | 0.623 |
| religious_belief | 498 | 0.484 | 0.000 |
| race_ethnicity | 733 | 0.462 | 0.000 |
| blood_type | 475 | 0.373 | 0.577 |
| political_view | 396 | 0.265 | 0.000 |
| street_address | 1663 | 0.221 | 0.664 |
| sexuality | 228 | 0.189 | 0.000 |
| gender | 449 | 0.053 | 0.611 |
| employment_status | 716 | 0.041 | 0.619 |
| occupation | 3153 | 0.035 | 0.018 |
| education_level | 1032 | 0.016 | 0.000 |

## Slice: locale

| Value | Docs | Detection recall | Char precision |
| --- | ---: | ---: | ---: |
| intl | 4957 | 0.789 | 0.877 |
| us | 4958 | 0.770 | 0.872 |

## Slice: document_format

| Value | Docs | Detection recall | Char precision |
| --- | ---: | ---: | ---: |
| structured | 4794 | 0.768 | 0.834 |
| unstructured | 5121 | 0.794 | 0.929 |

## Slice: domain

| Value | Docs | Detection recall | Char precision |
| --- | ---: | ---: | ---: |
| Agriculture | 248 | 0.754 | 0.875 |
| Automotive | 354 | 0.821 | 0.876 |
| Biotechnology | 326 | 0.787 | 0.863 |
| Chemicals | 194 | 0.790 | 0.790 |
| Civil Rights | 364 | 0.649 | 0.861 |
| Construction | 376 | 0.756 | 0.859 |
| Consumer Goods | 248 | 0.805 | 0.853 |
| Cybersecurity | 384 | 0.892 | 0.888 |
| Ecommerce | 346 | 0.829 | 0.866 |
| Education | 310 | 0.648 | 0.859 |
| Energy | 306 | 0.794 | 0.886 |
| Entertainment | 342 | 0.743 | 0.828 |
| Finance | 370 | 0.802 | 0.885 |
| Government | 336 | 0.767 | 0.871 |
| Healthcare | 370 | 0.781 | 0.813 |
| Hospitality | 306 | 0.822 | 0.883 |
| Identity Management | 380 | 0.842 | 0.898 |
| Identity Verification Services | 350 | 0.816 | 0.903 |
| Insurance | 316 | 0.800 | 0.917 |
| Legal | 341 | 0.749 | 0.909 |
| Logistics | 352 | 0.784 | 0.902 |
| Manufacturing | 230 | 0.725 | 0.890 |
| Media | 308 | 0.738 | 0.836 |
| Non-Profit | 360 | 0.748 | 0.869 |
| Pharmaceuticals | 276 | 0.787 | 0.827 |
| Real Estate | 356 | 0.696 | 0.881 |
| Retail | 310 | 0.791 | 0.896 |
| Technology | 423 | 0.862 | 0.903 |
| Telecommunications | 381 | 0.880 | 0.914 |
| Transportation | 352 | 0.794 | 0.903 |

## Slice: value seen in training

An entity is *seen* when its value (case/whitespace-insensitive) occurs as a PII span in
the training split. In production almost every value is unseen.

| Group | Entities | Detection recall | Label-mix adjusted |
| --- | ---: | ---: | ---: |
| seen | 45382 | 0.704 | 0.773 |
| unseen | 36388 | 0.874 | 0.748 |

Unseen share of entities: 0.445. The raw recalls mix different
labels (reused values are mostly names, companies and dates; unseen ones mostly IDs).
The adjusted column weights both groups' per-label recall by each label's total support,
over the 40 labels with at least 20 entities per group
(0.875 of entities). **Memorisation gap** (adjusted seen - unseen): **+0.025**.

Per label (labels with at least 50 seen and 50 unseen entities, largest recall gap first):

| Label | Seen | Seen recall | Unseen | Unseen recall | Gap |
| --- | ---: | ---: | ---: | ---: | ---: |
| time | 1959 | 0.816 | 175 | 0.623 | +0.193 |
| date | 7270 | 0.957 | 338 | 0.817 | +0.140 |
| company_name | 5623 | 0.604 | 2828 | 0.483 | +0.121 |
| city | 1695 | 0.743 | 246 | 0.642 | +0.100 |
| last_name | 3455 | 0.834 | 958 | 0.735 | +0.099 |
| http_cookie | 130 | 0.862 | 441 | 0.766 | +0.095 |
| coordinate | 245 | 0.698 | 572 | 0.607 | +0.091 |
| url | 993 | 0.944 | 3389 | 0.896 | +0.047 |
| certificate_license_number | 71 | 0.972 | 665 | 0.926 | +0.046 |
| first_name | 5438 | 0.805 | 523 | 0.778 | +0.027 |
| tax_id | 70 | 0.986 | 193 | 0.964 | +0.022 |
| user_name | 246 | 0.898 | 1054 | 0.877 | +0.022 |
| account_number | 105 | 1.000 | 849 | 0.979 | +0.021 |
| employee_id | 566 | 0.998 | 481 | 0.981 | +0.017 |
| api_key | 62 | 1.000 | 535 | 0.983 | +0.017 |
| medical_record_number | 157 | 0.994 | 537 | 0.983 | +0.010 |
| mac_address | 176 | 1.000 | 360 | 0.992 | +0.008 |
| occupation | 2904 | 0.035 | 249 | 0.028 | +0.007 |
| health_plan_beneficiary_number | 147 | 1.000 | 496 | 0.996 | +0.004 |
| postcode | 311 | 0.939 | 531 | 0.938 | +0.001 |
| biometric_identifier | 191 | 1.000 | 881 | 1.000 | +0.000 |
| credit_debit_card | 166 | 1.000 | 745 | 1.000 | +0.000 |
| date_of_birth | 308 | 1.000 | 955 | 1.000 | +0.000 |
| device_identifier | 91 | 1.000 | 411 | 1.000 | +0.000 |
| customer_id | 252 | 0.996 | 1421 | 0.999 | -0.003 |
| ipv6 | 177 | 0.994 | 327 | 1.000 | -0.006 |
| phone_number | 187 | 0.973 | 2284 | 0.992 | -0.019 |
| street_address | 521 | 0.190 | 1142 | 0.236 | -0.046 |
| password | 471 | 0.832 | 341 | 0.921 | -0.089 |
| date_time | 50 | 0.640 | 1348 | 0.990 | -0.350 |

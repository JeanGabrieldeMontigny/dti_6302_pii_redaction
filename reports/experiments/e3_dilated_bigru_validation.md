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
| ms_per_doc | 5.9742 |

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

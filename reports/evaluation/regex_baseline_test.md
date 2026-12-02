# regex_baseline on test

| Metric | Value |
| --- | ---: |
| n_docs | 99990 |
| n_entities | 850168 |
| detection_recall | 0.3147 |
| char_precision | 0.9909 |
| char_recall | 0.4598 |
| type_macro_f1 | 0.2607 |
| type_accuracy | 0.8783 |
| ms_per_doc | 0.1155 |

## Per label

| Label | Support | Detection recall | Type F1 |
| --- | ---: | ---: | ---: |
| mac_address | 4250 | 1.000 | 0.999 |
| ipv4 | 6078 | 1.000 | 0.999 |
| date_of_birth | 18077 | 1.000 | 0.000 |
| ssn | 6062 | 0.998 | 0.925 |
| email | 53921 | 0.994 | 0.999 |
| ipv6 | 3139 | 0.984 | 0.674 |
| credit_debit_card | 12866 | 0.982 | 0.950 |
| date_time | 13220 | 0.960 | 0.983 |
| url | 37844 | 0.947 | 0.996 |
| date | 73830 | 0.882 | 0.876 |
| fax_number | 6423 | 0.862 | 0.000 |
| phone_number | 23925 | 0.830 | 0.827 |
| coordinate | 7658 | 0.713 | 0.999 |
| time | 24505 | 0.560 | 0.874 |
| tax_id | 1301 | 0.507 | 0.000 |
| device_identifier | 2507 | 0.384 | 0.000 |
| national_id | 2846 | 0.245 | 0.000 |
| account_number | 16690 | 0.107 | 0.000 |
| health_plan_beneficiary_number | 10558 | 0.052 | 0.000 |
| medical_record_number | 11098 | 0.032 | 0.000 |
| postcode | 6279 | 0.017 | 0.892 |
| unique_id | 1777 | 0.012 | 0.000 |
| user_name | 15798 | 0.007 | 0.000 |
| certificate_license_number | 3002 | 0.004 | 0.000 |
| age | 7166 | 0.003 | 0.000 |
| pin | 6456 | 0.003 | 0.000 |
| api_key | 4667 | 0.002 | 0.000 |
| first_name | 84030 | 0.002 | 0.000 |
| password | 6985 | 0.002 | 0.000 |
| license_plate | 4078 | 0.001 | 0.000 |
| customer_id | 20500 | 0.001 | 0.000 |
| swift_bic | 5557 | 0.001 | 0.000 |
| political_view | 6402 | 0.000 | 0.000 |
| employee_id | 8878 | 0.000 | 0.000 |
| vehicle_identifier | 4561 | 0.000 | 0.000 |
| last_name | 59587 | 0.000 | 0.000 |
| http_cookie | 4891 | 0.000 | 0.000 |
| company_name | 54821 | 0.000 | 0.000 |
| bank_routing_number | 8352 | 0.000 | 0.000 |
| race_ethnicity | 9243 | 0.000 | 0.000 |
| street_address | 16877 | 0.000 | 0.000 |
| biometric_identifier | 11379 | 0.000 | 0.000 |
| county | 8460 | 0.000 | 0.000 |
| language | 8651 | 0.000 | 0.000 |
| city | 18344 | 0.000 | 0.000 |
| employment_status | 11018 | 0.000 | 0.000 |
| blood_type | 5539 | 0.000 | - |
| country | 23467 | 0.000 | - |
| cvv | 4843 | 0.000 | - |
| education_level | 9374 | 0.000 | - |
| gender | 7645 | 0.000 | - |
| occupation | 36872 | 0.000 | - |
| religious_belief | 6253 | 0.000 | - |
| sexuality | 3312 | 0.000 | - |
| state | 18306 | 0.000 | - |

## Slice: locale

| Value | Docs | Detection recall | Char precision |
| --- | ---: | ---: | ---: |
| intl | 49993 | 0.326 | 0.992 |
| us | 49997 | 0.303 | 0.989 |

## Slice: document_format

| Value | Docs | Detection recall | Char precision |
| --- | ---: | ---: | ---: |
| structured | 49413 | 0.321 | 0.988 |
| unstructured | 50577 | 0.307 | 0.995 |

## Slice: domain

| Value | Docs | Detection recall | Char precision |
| --- | ---: | ---: | ---: |
| Access Control Systems | 3728 | 0.322 | 0.993 |
| Advertising | 3464 | 0.392 | 0.995 |
| Automobile | 3066 | 0.288 | 0.996 |
| Banking | 3839 | 0.318 | 0.996 |
| Brokerage | 3762 | 0.326 | 0.998 |
| Casualty | 3464 | 0.303 | 0.995 |
| Consulting | 3620 | 0.367 | 0.996 |
| Credit | 3714 | 0.353 | 0.995 |
| Disability | 3634 | 0.287 | 0.995 |
| Elections | 3392 | 0.270 | 0.991 |
| Environmental | 3145 | 0.325 | 0.997 |
| Fitness | 3258 | 0.352 | 0.997 |
| Health | 3557 | 0.234 | 0.991 |
| Healthcare Providers | 3500 | 0.252 | 0.982 |
| Human Resources | 3566 | 0.224 | 0.991 |
| Information Technology | 3786 | 0.542 | 0.948 |
| Insurance | 3103 | 0.323 | 0.997 |
| Investment | 3496 | 0.350 | 0.999 |
| Life | 3632 | 0.290 | 0.995 |
| Marketing | 3620 | 0.393 | 0.994 |
| Mortgage | 3229 | 0.169 | 0.995 |
| Product | 2811 | 0.333 | 0.995 |
| Property | 2929 | 0.237 | 0.995 |
| Public Safety | 3084 | 0.356 | 0.993 |
| Services | 3574 | 0.392 | 0.997 |
| Social Science | 3575 | 0.101 | 0.991 |
| Sports | 3190 | 0.338 | 0.995 |
| Travel | 3458 | 0.383 | 0.997 |
| User Account and Transaction Services | 3794 | 0.422 | 0.980 |

## Slice: value seen in training

An entity is *seen* when its value (case/whitespace-insensitive) occurs as a PII span in
the training split. In production almost every value is unseen.

| Group | Entities | Detection recall | Label-mix adjusted |
| --- | ---: | ---: | ---: |
| seen | 449094 | 0.207 | 0.295 |
| unseen | 401074 | 0.435 | 0.297 |

Unseen share of entities: 0.472. The raw recalls mix different
labels (reused values are mostly names, companies and dates; unseen ones mostly IDs).
The adjusted column weights both groups' per-label recall by each label's total support,
over the 49 labels with at least 20 entities per group
(0.952 of entities). **Memorisation gap** (adjusted seen - unseen): **-0.002**.

Per label (labels with at least 50 seen and 50 unseen entities, largest recall gap first):

| Label | Seen | Seen recall | Unseen | Unseen recall | Gap |
| --- | ---: | ---: | ---: | ---: | ---: |
| device_identifier | 656 | 0.832 | 1851 | 0.225 | +0.608 |
| tax_id | 349 | 0.713 | 952 | 0.432 | +0.282 |
| time | 21775 | 0.591 | 2730 | 0.311 | +0.280 |
| date | 69969 | 0.894 | 3861 | 0.670 | +0.224 |
| account_number | 1885 | 0.215 | 14805 | 0.093 | +0.123 |
| url | 2427 | 1.000 | 35417 | 0.944 | +0.056 |
| certificate_license_number | 188 | 0.021 | 2814 | 0.002 | +0.019 |
| credit_debit_card | 2624 | 0.989 | 10242 | 0.980 | +0.009 |
| unique_id | 152 | 0.020 | 1625 | 0.012 | +0.008 |
| ipv6 | 1160 | 0.989 | 1979 | 0.981 | +0.007 |
| user_name | 2191 | 0.011 | 13607 | 0.006 | +0.005 |
| health_plan_beneficiary_number | 2441 | 0.055 | 8117 | 0.051 | +0.004 |
| pin | 645 | 0.006 | 5811 | 0.003 | +0.004 |
| political_view | 6098 | 0.000 | 304 | 0.000 | +0.000 |
| race_ethnicity | 8818 | 0.000 | 425 | 0.000 | +0.000 |
| ipv4 | 125 | 1.000 | 5953 | 1.000 | +0.000 |
| county | 7748 | 0.000 | 712 | 0.000 | +0.000 |
| city | 15605 | 0.000 | 2739 | 0.000 | +0.000 |
| language | 8579 | 0.000 | 72 | 0.000 | +0.000 |
| country | 23414 | 0.000 | 53 | 0.000 | +0.000 |
| cvv | 4575 | 0.000 | 268 | 0.000 | +0.000 |
| education_level | 8984 | 0.000 | 390 | 0.000 | +0.000 |
| mac_address | 1535 | 1.000 | 2715 | 1.000 | +0.000 |
| occupation | 30618 | 0.000 | 6254 | 0.000 | +0.000 |
| religious_belief | 6151 | 0.000 | 102 | 0.000 | +0.000 |
| state | 17906 | 0.000 | 400 | 0.000 | +0.000 |
| company_name | 7336 | 0.000 | 47485 | 0.000 | -0.000 |
| biometric_identifier | 2393 | 0.000 | 8986 | 0.000 | -0.000 |
| street_address | 5048 | 0.000 | 11829 | 0.000 | -0.000 |
| date_of_birth | 4835 | 0.999 | 13242 | 1.000 | -0.000 |
| bank_routing_number | 716 | 0.000 | 7636 | 0.000 | -0.000 |
| last_name | 47379 | 0.000 | 12208 | 0.001 | -0.000 |
| vehicle_identifier | 84 | 0.000 | 4477 | 0.000 | -0.000 |
| customer_id | 3334 | 0.001 | 17166 | 0.001 | -0.000 |
| http_cookie | 1085 | 0.000 | 3806 | 0.001 | -0.001 |
| swift_bic | 122 | 0.000 | 5435 | 0.001 | -0.001 |
| employee_id | 4752 | 0.000 | 4126 | 0.001 | -0.001 |
| license_plate | 142 | 0.000 | 3936 | 0.001 | -0.001 |
| api_key | 402 | 0.000 | 4265 | 0.002 | -0.002 |
| coordinate | 2239 | 0.711 | 5419 | 0.713 | -0.002 |
| password | 4284 | 0.000 | 2701 | 0.003 | -0.003 |
| phone_number | 1428 | 0.822 | 22497 | 0.831 | -0.009 |
| first_name | 76602 | 0.000 | 7428 | 0.015 | -0.015 |
| postcode | 2100 | 0.005 | 4179 | 0.023 | -0.018 |
| medical_record_number | 2471 | 0.017 | 8627 | 0.036 | -0.019 |
| fax_number | 188 | 0.819 | 6235 | 0.863 | -0.044 |
| national_id | 156 | 0.147 | 2690 | 0.251 | -0.103 |
| date_time | 428 | 0.678 | 12792 | 0.969 | -0.291 |
| email | 266 | 0.534 | 53655 | 0.996 | -0.462 |

# e2_dilated_cnn_best_decode on test

| Metric | Value |
| --- | ---: |
| n_docs | 99990 |
| n_entities | 850168 |
| detection_recall | 0.9791 |
| char_precision | 0.8558 |
| char_recall | 0.9871 |
| type_macro_f1 | 0.9773 |
| type_accuracy | 0.9808 |
| ms_per_doc | 2.9482 |

## Per label

| Label | Support | Detection recall | Type F1 |
| --- | ---: | ---: | ---: |
| device_identifier | 2507 | 1.000 | 0.963 |
| ipv6 | 3139 | 1.000 | 0.998 |
| mac_address | 4250 | 1.000 | 0.999 |
| ssn | 6062 | 1.000 | 0.988 |
| swift_bic | 5557 | 1.000 | 0.997 |
| phone_number | 23925 | 1.000 | 0.972 |
| date_of_birth | 18077 | 1.000 | 0.993 |
| fax_number | 6423 | 1.000 | 0.897 |
| ipv4 | 6078 | 1.000 | 0.997 |
| employee_id | 8878 | 1.000 | 0.996 |
| bank_routing_number | 8352 | 1.000 | 0.992 |
| account_number | 16690 | 1.000 | 0.978 |
| health_plan_beneficiary_number | 10558 | 1.000 | 0.994 |
| medical_record_number | 11098 | 1.000 | 0.991 |
| customer_id | 20500 | 0.999 | 0.985 |
| biometric_identifier | 11379 | 0.999 | 0.998 |
| certificate_license_number | 3002 | 0.999 | 0.969 |
| api_key | 4667 | 0.999 | 0.982 |
| credit_debit_card | 12866 | 0.999 | 0.997 |
| url | 37844 | 0.999 | 0.995 |
| vehicle_identifier | 4561 | 0.998 | 0.992 |
| license_plate | 4078 | 0.998 | 0.994 |
| unique_id | 1777 | 0.998 | 0.864 |
| country | 23467 | 0.997 | 0.981 |
| pin | 6456 | 0.997 | 0.978 |
| coordinate | 7658 | 0.997 | 0.999 |
| email | 53921 | 0.996 | 0.998 |
| gender | 7645 | 0.995 | 0.994 |
| last_name | 59587 | 0.995 | 0.977 |
| national_id | 2846 | 0.995 | 0.963 |
| tax_id | 1301 | 0.995 | 0.913 |
| postcode | 6279 | 0.994 | 0.988 |
| employment_status | 11018 | 0.992 | 0.994 |
| first_name | 84030 | 0.992 | 0.977 |
| race_ethnicity | 9243 | 0.990 | 0.919 |
| cvv | 4843 | 0.987 | 0.993 |
| user_name | 15798 | 0.985 | 0.974 |
| date_time | 13220 | 0.984 | 0.982 |
| password | 6985 | 0.984 | 0.988 |
| http_cookie | 4891 | 0.983 | 0.989 |
| blood_type | 5539 | 0.983 | 0.996 |
| language | 8651 | 0.983 | 0.958 |
| city | 18344 | 0.982 | 0.902 |
| street_address | 16877 | 0.981 | 0.995 |
| date | 73830 | 0.978 | 0.993 |
| state | 18306 | 0.975 | 0.934 |
| sexuality | 3312 | 0.975 | 0.989 |
| religious_belief | 6253 | 0.973 | 0.975 |
| age | 7166 | 0.973 | 0.990 |
| county | 8460 | 0.972 | 0.980 |
| political_view | 6402 | 0.971 | 0.962 |
| education_level | 9374 | 0.947 | 0.992 |
| time | 24505 | 0.943 | 0.991 |
| company_name | 54821 | 0.941 | 0.975 |
| occupation | 36872 | 0.827 | 0.980 |

## Slice: locale

| Value | Docs | Detection recall | Char precision |
| --- | ---: | ---: | ---: |
| intl | 49993 | 0.980 | 0.860 |
| us | 49997 | 0.978 | 0.852 |

## Slice: document_format

| Value | Docs | Detection recall | Char precision |
| --- | ---: | ---: | ---: |
| structured | 49413 | 0.973 | 0.815 |
| unstructured | 50577 | 0.986 | 0.912 |

## Slice: domain

| Value | Docs | Detection recall | Char precision |
| --- | ---: | ---: | ---: |
| Access Control Systems | 3728 | 0.985 | 0.884 |
| Advertising | 3464 | 0.979 | 0.881 |
| Automobile | 3066 | 0.987 | 0.852 |
| Banking | 3839 | 0.985 | 0.904 |
| Brokerage | 3762 | 0.976 | 0.900 |
| Casualty | 3464 | 0.987 | 0.885 |
| Consulting | 3620 | 0.968 | 0.899 |
| Credit | 3714 | 0.983 | 0.887 |
| Disability | 3634 | 0.979 | 0.811 |
| Elections | 3392 | 0.980 | 0.831 |
| Environmental | 3145 | 0.979 | 0.935 |
| Fitness | 3258 | 0.965 | 0.729 |
| Health | 3557 | 0.983 | 0.743 |
| Healthcare Providers | 3500 | 0.975 | 0.808 |
| Human Resources | 3566 | 0.976 | 0.820 |
| Information Technology | 3786 | 0.986 | 0.901 |
| Insurance | 3103 | 0.983 | 0.877 |
| Investment | 3496 | 0.989 | 0.922 |
| Life | 3632 | 0.983 | 0.848 |
| Marketing | 3620 | 0.971 | 0.891 |
| Mortgage | 3229 | 0.976 | 0.801 |
| Product | 2811 | 0.980 | 0.872 |
| Property | 2929 | 0.983 | 0.812 |
| Public Safety | 3084 | 0.985 | 0.840 |
| Services | 3574 | 0.980 | 0.840 |
| Social Science | 3575 | 0.977 | 0.776 |
| Sports | 3190 | 0.957 | 0.851 |
| Travel | 3458 | 0.985 | 0.858 |
| User Account and Transaction Services | 3794 | 0.984 | 0.867 |

## Slice: value seen in training

An entity is *seen* when its value (case/whitespace-insensitive) occurs as a PII span in
the training split. In production almost every value is unseen.

| Group | Entities | Detection recall | Label-mix adjusted |
| --- | ---: | ---: | ---: |
| seen | 449094 | 0.982 | 0.959 |
| unseen | 401074 | 0.976 | 0.906 |

Unseen share of entities: 0.472. The raw recalls mix different
labels (reused values are mostly names, companies and dates; unseen ones mostly IDs).
The adjusted column weights both groups' per-label recall by each label's total support,
over the 49 labels with at least 20 entities per group
(0.952 of entities). **Memorisation gap** (adjusted seen - unseen): **+0.053**.

Per label (labels with at least 50 seen and 50 unseen entities, largest recall gap first):

| Label | Seen | Seen recall | Unseen | Unseen recall | Gap |
| --- | ---: | ---: | ---: | ---: | ---: |
| education_level | 8984 | 0.978 | 390 | 0.233 | +0.745 |
| language | 8579 | 0.989 | 72 | 0.292 | +0.697 |
| country | 23414 | 0.998 | 53 | 0.604 | +0.395 |
| occupation | 30618 | 0.887 | 6254 | 0.537 | +0.350 |
| time | 21775 | 0.977 | 2730 | 0.669 | +0.308 |
| state | 17906 | 0.980 | 400 | 0.750 | +0.230 |
| date | 69969 | 0.985 | 3861 | 0.839 | +0.147 |
| county | 7748 | 0.983 | 712 | 0.858 | +0.124 |
| political_view | 6098 | 0.975 | 304 | 0.901 | +0.073 |
| company_name | 7336 | 0.995 | 47485 | 0.932 | +0.063 |
| race_ethnicity | 8818 | 0.992 | 425 | 0.934 | +0.058 |
| religious_belief | 6151 | 0.974 | 102 | 0.941 | +0.032 |
| first_name | 76602 | 0.994 | 7428 | 0.968 | +0.026 |
| city | 15605 | 0.986 | 2739 | 0.961 | +0.025 |
| password | 4284 | 0.988 | 2701 | 0.977 | +0.010 |
| user_name | 2191 | 0.992 | 13607 | 0.983 | +0.009 |
| last_name | 47379 | 0.996 | 12208 | 0.991 | +0.005 |
| street_address | 5048 | 0.984 | 11829 | 0.979 | +0.005 |
| coordinate | 2239 | 0.998 | 5419 | 0.996 | +0.002 |
| url | 2427 | 1.000 | 35417 | 0.999 | +0.001 |
| api_key | 402 | 1.000 | 4265 | 0.999 | +0.001 |
| certificate_license_number | 188 | 1.000 | 2814 | 0.999 | +0.001 |
| fax_number | 188 | 1.000 | 6235 | 1.000 | +0.000 |
| medical_record_number | 2471 | 1.000 | 8627 | 1.000 | +0.000 |
| phone_number | 1428 | 1.000 | 22497 | 1.000 | +0.000 |
| device_identifier | 656 | 1.000 | 1851 | 1.000 | +0.000 |
| ipv6 | 1160 | 1.000 | 1979 | 1.000 | +0.000 |
| mac_address | 1535 | 1.000 | 2715 | 1.000 | +0.000 |
| swift_bic | 122 | 1.000 | 5435 | 1.000 | +0.000 |
| employee_id | 4752 | 1.000 | 4126 | 1.000 | -0.000 |
| date_of_birth | 4835 | 1.000 | 13242 | 1.000 | -0.000 |
| customer_id | 3334 | 0.999 | 17166 | 1.000 | -0.000 |
| tax_id | 349 | 0.994 | 952 | 0.995 | -0.000 |
| health_plan_beneficiary_number | 2441 | 0.999 | 8117 | 1.000 | -0.001 |
| account_number | 1885 | 0.998 | 14805 | 1.000 | -0.001 |
| biometric_identifier | 2393 | 0.998 | 8986 | 1.000 | -0.002 |
| pin | 645 | 0.994 | 5811 | 0.998 | -0.004 |
| bank_routing_number | 716 | 0.996 | 7636 | 1.000 | -0.004 |
| credit_debit_card | 2624 | 0.995 | 10242 | 1.000 | -0.005 |
| license_plate | 142 | 0.993 | 3936 | 0.998 | -0.005 |
| ipv4 | 125 | 0.992 | 5953 | 1.000 | -0.008 |
| national_id | 156 | 0.987 | 2690 | 0.995 | -0.008 |
| postcode | 2100 | 0.987 | 4179 | 0.997 | -0.010 |
| unique_id | 152 | 0.987 | 1625 | 0.999 | -0.012 |
| cvv | 4575 | 0.987 | 268 | 1.000 | -0.013 |
| vehicle_identifier | 84 | 0.964 | 4477 | 0.999 | -0.035 |
| http_cookie | 1085 | 0.950 | 3806 | 0.993 | -0.042 |
| date_time | 428 | 0.918 | 12792 | 0.986 | -0.068 |
| email | 266 | 0.590 | 53655 | 0.998 | -0.407 |

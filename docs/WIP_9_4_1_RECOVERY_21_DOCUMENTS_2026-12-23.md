# WIP-9.4.1 targeted physical document recovery list

Evidence read from S13 document_intelligence on 2026-12-23. This is a plan only: no links fetched, no queue or document rows changed, no files downloaded. Five existing S13_V2_DOWNLOAD_ONLY queue rows remain untouched.

## 14 missing documents

Columns: procurement_id | source document ID (canonical_source_document_id) | physical_download_key | file name

329187 | 60991281 | 01A0D39FEF687643ADA91CE18096CAE7 | ПСД.part1.rar
329187 | 60991282 | 01A0D3A048477A9FAE7FE47EE69D8021 | ПСД.part2.rar
329187 | 60991276 | 01A0D39F900472E79DEBCA0A507E5C6E | ПСД.part3.rar
329187 | 60991278 | 01A0D3A0A2ED77B4BF6C9E078629BC10 | ПСД.part4.rar
329187 | 60991277 | 01A0D3A0FF4B7D8089F1A89B1941C7C4 | ПСД.part5.rar
329187 | 60991280 | 01A0D3A161317BE08EB3AB09B639F8CF | ПСД.part6.rar
329187 | 60991279 | 01A0D3A1582E7A6393E4B41498F07824 | ПСД.part7.rar
486451 | 62508928 | 0b9685d9967d46eb2882273ce3721504475ea37fb84d4caa626a32d47ca02f3e | + Прил. 1. Проект ГК.zip
486451 | 62508935 | 537f80a2d362fb33068f203052069143aaf513787b9373e07f515c9b7457f5fc | + Прил. 5.1 Проекнтная документация.part2.rar
486451 | 62508936 | 03287533441ef824ddeac352142636d5f9bbd0b9f26553d720e11ba1597133d9 | + Прил. 5.1 Проекнтная документация.part1.rar
486451 | 62508937 | b78dda13a0a0d5de8e7cc178911b3d92488283e9d5bc937987738b032b54fd15 | + Прил. 5.1 Проекнтная документация.part3.rar
486451 | 62508938 | 2fe4a3fe6f053f7d9931578baf340553dd61c267517ea056bfe576a7853960db | + Прил. 5.1 Проекнтная документация.part4.rar
486242 | 62506006 | 9c2a02d809041b3958d804a1c85a99ab0c34408ab847497d8bc0fde2b3bb8402 | Обоснование НМЦК.zip
486242 | 62506007 | 9663b297ddeeebfa4eafb23463716380a90e5f20d0558c7974b1ea6b2366b814 | Проект МК дом Скляево.zip

## 7 documents with unresolved physical identity

Keep both/all source rows as distinct items. Do not select a winner or copy the shared legacy artifact as if identity were proven.

473936 | document_files.id 293061 | source document ID 62111614 | physical key 01A18D03D87D726F99E252A956669B6D | Приложение №1 Описание объекта закупки.docx | shared path /data/tender-documents/downloads-open/379850/Приложение №1 Описание объекта закупки.docx
473936 | document_files.id 319440 | source document ID 62563026 | physical key 415e77e31d4d12f3b8fa53223950f046f2124d143ac6cde6b439750de103e068 | Приложение №1 Описание объекта закупки.docx | same shared path

473936 | document_files.id 293064 | source document ID 62111617 | physical key 01A18D03CDB07D439147A17F023A26A2 | медико техническое задание.pdf | shared path /data/tender-documents/downloads-open/379850/медико техническое задание.pdf
473936 | document_files.id 319439 | source document ID 62563031 | physical key 35d3daa5866ec4974780a17d8639a1a32bb4c5ba7a842a4b974659b245267d9d | медико техническое задание.pdf | same shared path

486664 | document_files.id 319441 | source document ID 62539759 | physical key 51a18c760b64058868febe58ab18a36b3a03d1ccef8fc9321cd277e0625e5430 | Приложение к ТЗ Сит.план.zip | shared path /data/tender-documents/downloads-open/379852/Приложение к ТЗ Сит.план.zip
486664 | document_files.id 319442 | source document ID 62513453 | physical key 95f5c196a387e09ae04dc35a0f9d7f77bc98947d0af5face79701615c3379dc0 | Приложение к ТЗ Сит.план.zip | same shared path
486664 | document_files.id 319443 | source document ID 62587711 | physical key 3820c5316bf09e12b1c6f65754d3518fcb20cb71bd65060b60b088d40b88169e | Приложение к ТЗ Сит.план.zip | same shared path

All references above are source-document IDs / physical keys from the existing document DB; confirmation against the current S7 resolver remains required immediately before any separately authorized HTTP recovery.

-- Run from psql. A temporary schema is discarded at the end.
\set ON_ERROR_STOP on
BEGIN;
CREATE SCHEMA order_lab_demo;
SET LOCAL search_path = order_lab_demo;
\ir schema.sql
INSERT INTO run VALUES (1,'MH-1');
INSERT INTO job VALUES
 (1,'A01',1,28,30),(1,'A02',2,12,40),(1,'A03',3,8,15),(1,'A04',4,10,25),
 (1,'A05',5,15,50),(1,'A06',6,5,36),(1,'A07',7,12,65),(1,'A08',8,8,75);
WITH ranking(code,pos) AS (VALUES
 ('A03',1),('A04',2),('A06',3),('A02',4),
 ('A05',5),('A07',6),('A08',7),('A01',8)
), timing AS (
 SELECT run_id, code, pos, due, SUM(minutes) OVER (ORDER BY pos) AS finish
 FROM job JOIN ranking USING(code) WHERE run_id=1
)
INSERT INTO slot SELECT run_id,code,pos,finish,GREATEST(0,finish-due) FROM timing;
SELECT COUNT(*) AS total, COUNT(*) FILTER (WHERE delay>0) AS late,
       MAX(delay) AS max_delay FROM slot WHERE run_id=1;
SELECT code, due, finish, delay FROM job JOIN slot USING(run_id,code)
WHERE run_id=1 AND delay>0;
INSERT INTO review VALUES (1,'A01','reschedule');
UPDATE review SET decision='extra_station'
WHERE run_id=1 AND code='A01' RETURNING code,decision;
ROLLBACK;

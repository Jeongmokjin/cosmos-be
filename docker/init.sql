-- 테스트가 개발 데이터를 지우지 않도록 DB를 분리한다
CREATE DATABASE IF NOT EXISTS cosmos_test CHARACTER SET utf8mb4;
GRANT ALL PRIVILEGES ON cosmos_test.* TO 'cosmos'@'%';

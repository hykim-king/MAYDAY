import oracledb
from db_connection import DBConnection
from member.member_dto import MemberDTO
from common.search_dto import SearchDTO


class MemberDAO:

    # ---------- 튜플 값을 딕셔너리로 ---------- 
    @staticmethod
    def set_rowfactory(cursor):
        columns = [column[0].lower() for column in cursor.description]
        # 테스트
        # print("columns:", columns)
        cursor.rowfactory = lambda *args: dict(zip(columns, args))

    # ---------- params 메서드 생성 ----------
    @staticmethod
    def member_params(member:MemberDTO) -> dict:
        return {
            "member_id" : member.member_id,
            "member_name" : member.member_name,
            "email" : member.email
                }


    # ==================== 회원 등록 ====================
    ##### 드론 사용자(USER) & 관리자(ADMIN)
    def do_save(self,conn:oracledb.Connection, member:MemberDTO):
        sql = """
            INSERT INTO member (
                member_id,
                member_name,
                hash_password,
                role_cd,
                email,
                reg_dt
                )
            values(
                :member_id,
                :member_name,
                :hash_password,
                :role_cd,
                :email,
                SYSDATE)
                """
        row_count = 0
        with conn.cursor() as cursor:
            # sql 실행
            cursor.execute(
                sql, {
                "member_id" : member.member_id,
                "member_name" : member.member_name,
                "hash_password" : member.hash_password,
                "role_cd" : member.role_cd,
                "email" : member.email
                }
            )
            row_count = cursor.rowcount
        return row_count


    # ==================== 로그인용 회원 조회 ====================
    # 로그인할 때 필요한 회원 정보를 가져온다.
    def get_login_member(self, conn:oracledb.connection, member_id:str) -> MemberDTO|None:
        sql = """
            SELECT member_id,
                member_name,
                hash_password,
                role_cd,
                email
            FROM member
            WHERE member_id = :member_id
            """
        with conn.cursor() as cursor:
            cursor.execute(sql, {"member_id":member_id})
            self.set_rowfactory(cursor)
            # 결과 조회
            row = cursor.fetchone()
            if row is None:
                return None
            # 딕셔너리에서 값들을 뽑아 MemberDTO 객체를 새로 만든다.
            out_member = MemberDTO(
                member_id = row['member_id'],
                member_name = row['member_name'],
                hash_password = row['hash_password'],
                role_cd = row['role_cd'],
                email = row['email']
            )
            return out_member


    # ==================== 회원 목록 페이징 ====================
    ##### 아이디(member_id), 이름(member_name) 가지고 조회 가능
    ##### 조회 순서 : 관리자 -> 이름 -> 아이디
    def do_retrieve(self, conn:oracledb.Connection, search:SearchDTO) -> list[MemberDTO]:
        # 회원 목록 리스트
        members : list[MemberDTO] = []
        # 페이징 파라미터 검증 (페이지 번호나 크기가 0이나 음수이어서는 안 된다.)
        if search.page_no < 1 or search.page_size < 1:
            raise ValueError("페이지 번호와 크기는 1 이상이어야 합니다.")
        # 바인딩 변수 할당
        params = {"page_size":search.page_size, "page_no":search.page_no}
        # 동적 where 조건 생성
        where_sql = ""
        search_word = search.search_word  # 검색어
        if search.search_div not in ("", "10", "20"):
            raise ValueError("잘못된 검색 구분입니다.")
        
        if search_word:
            # 아이디 검색
            if search.search_div == "10":
                where_sql = """
                    WHERE member_id LIKE :search_word
                """
                params["search_word"] = search_word + "%"

            # 이름 검색
            elif search.search_div == "20":
                where_sql = """
                    WHERE member_name LIKE :search_word
                """
                params["search_word"] = search_word + "%"
        print("where_sql:", where_sql)

        # 동적 sql 생성
        sql = f"""
            SELECT A.*, B.*
            FROM (
                SELECT tt1.rnum no,
                        tt1.member_id,
                        tt1.member_name,
                        tt1.role_cd,
                        tt1.email,
                        to_char(tt1.reg_dt,'YYYY/MM/DD') reg_dt
                FROM (
                    SELECT rownum AS rnum, t1.*
                    FROM(
                        SELECT *
                        FROM member
                        {where_sql}
                        ORDER BY CASE role_cd WHEN 'ADMIN' THEN 0 ELSE 1 END,
                                member_name,
                                member_id
                    )t1
                    WHERE rownum <= :page_size * (:page_no - 1) + :page_size
                )tt1
                WHERE rnum >= :page_size * (:page_no - 1) + 1
            ) A CROSS JOIN (
                SELECT COUNT(*) total_cnt
                FROM member
                {where_sql}
            ) B
        """
        # cursor 생성
        with conn.cursor() as cursor:
            # sql 실행
            cursor.execute(sql, params)
            self.set_rowfactory(cursor)
            # 조회 결과
            rows = cursor.fetchall()
            # rows에서 row(딕셔너리)를 하나씩 꺼내 회원 한 명당 MemberDTO를 하나씩 만든다.
            for row in rows:
                member = MemberDTO(
                    no = row["no"],
                    member_id = row["member_id"],
                    member_name = row["member_name"],
                    role_cd = row["role_cd"],
                    email = row["email"],
                    reg_dt = row["reg_dt"],
                    total_cnt = row["total_cnt"]
                )
                members.append(member)

            print("조회 건수 :", len(members))

        return members


    # ==================== 전체 회원 조회 ====================
    # --------- 관리자(ADMIN)만 가능 ---------
    ##### 정렬 순서 : 역할(관리자->사용자) -> 아이디
    ##### 페이징
    ##### 비밀번호는 보여지지 않는다.
    def get_all(self, conn:oracledb.Connection) -> list[MemberDTO]:
        sql = """
            SELECT row_number() OVER (order by member_id) no,
                count(*) OVER () total_cnt, 
                member_id,
                member_name,
                role_cd,
                email,
                TO_CHAR(reg_dt,'YYYY/MM/DD HH24:MI:SS') reg_dt
            FROM member
            ORDER BY CASE role_cd WHEN 'ADMIN' THEN 0 ELSE 1 END,
                     member_id
            """
        members:list[MemberDTO] = []

        with conn.cursor() as cursor:
            cursor.execute(sql)
            self.set_rowfactory(cursor)

            rows = cursor.fetchall()

            for row in rows :
                member = MemberDTO(
                no = 0,  # 목록 내에서의 순번 (페이징)
                member_id = row['member_id'],
                member_name = row['member_name'],
                role_cd = row['role_cd'],
                email = row['email'],
                reg_dt = row['reg_dt'],
                total_cnt = 0  # 전체 건수 (페이징)
                )
                members.append(member)
            return members


    # ==================== 전체 회원 수 조회 ====================
    def get_count(self, conn:oracledb.Connection) -> int:
        sql = """
            SELECT count(*) cnt
            FROM member
            """
        count = 0
        # cursor 생성
        with conn.cursor() as cursor:
            cursor.execute(sql)
            # 결과(회원 수)는 한 행이므로 단건 조회, 단 튜플로 돌려준다.
            row = cursor.fetchone()
        # row 튜플에서 숫자 값만 꺼내기
        if row is not None:
            count = row[0]
        # print("# 4. 전체회원수: ", count)
        return count


    # ==================== 회원 단건 조회 ====================
    ##### 드론 사용자(USER) & 관리자(ADMIN)
    def do_select_one(self, conn:oracledb.Connection, member:MemberDTO) -> MemberDTO|None:
        sql = """
            SELECT member_id,
                member_name,
                role_cd,
                email,
                TO_CHAR(reg_dt, 'YYYY/MM/DD HH24:MI:SS') reg_dt
                FROM MEMBER
                WHERE member_id = :member_id
                """
        # 조회 결과
        out_member = None
        # cursor 생성
        with conn.cursor() as cursor :
            # sql 실행
            cursor.execute(sql, {"member_id":member.member_id})
            self.set_rowfactory(cursor)
            row = cursor.fetchone()
            if row is None:
                return None
            # 조회 결과
            out_member = MemberDTO(
                member_id = row['member_id'],
                member_name = row['member_name'],
                role_cd = row['role_cd'],
                email = row['email'],
                reg_dt = row['reg_dt']
            )
        return out_member
        

    # ==================== 3. 회원 정보 수정 ====================
    # --------- 드론 사용자(USER) & 관리자(ADMIN) ---------
    ##### 이름, 이메일만 변경 가능
    def do_update(self, conn:oracledb.Connection, member:MemberDTO) -> int:
        sql = """
        UPDATE member
        SET member_name = :member_name,
            email = :email
        WHERE member_id = :member_id
            """
        row_count = 0
        # DB 연결
        params = self.member_params(member)
        # cursor 생성
        with conn.cursor() as cursor:
            # SQL 실행
            cursor.execute(sql, params)
            # 제대로 수정되었는지 확인
            row_count = cursor.rowcount
            print("# 3. 처리 건수 cursor.rowcount:", row_count)
        return row_count

    # ==================== 회원 비밀번호 수정 ====================
    # --------- 본인 것만 가능 ---------
    def update_password(self, conn:oracledb.Connection, member:MemberDTO) -> int:
        sql = """
            UPDATE member
            SET hash_password = :hash_password
            WHERE member_id = :member_id,
                hash_password = :hash_password
            """
        row_count = 0
        params = {
            "hash_password" : member.hash_password,
            "member_id" : member.member_id
        }
        # cursor 생성
        with conn.cursor() as cursor:
            # sql 실행
            cursor.execute(sql, params)
            row_count = cursor.rowcount
        return row_count


    # ==================== 4. 회원 삭제 ====================
    # --------- 관리자(ADMIN)만 가능 ---------
    ##### 데이터까지 삭제
    def do_delete(self, conn:oracledb.Connection, member:MemberDTO)->int:
        sql = """
            DELETE FROM member
            WHERE member_id = :member_id
        """
        row_count = 0

        with conn.cursor() as cursor:
            cursor.execute(sql, {"member_id":member.member_id})
            row_count = cursor.rowcount
        return row_count


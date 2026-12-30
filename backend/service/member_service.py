import oracledb
from db_connection import DBConnection
from backend.dao.member_dao import MemberDAO
from backend.dto.member_dto import MemberDTO
from backend.security.password import verify_password
from backend.security.password import hash_password


class MemberService:

    def __init__(self, dao:MemberDAO):
        self.dao = dao

    # ==================== 회원 등록 ====================
    def do_save(self, conn:oracledb.Connection, member:MemberDTO, password:str) -> int:
        member.hash_password = hash_password(password)
        member.role_cd = "USER"  # 기본값 ('ADMIN'은 다른 'ADMIN'이 부여)

        with DBConnection.get_connection() as conn:
            try:
                result = self.dao.do_save(conn, member)
                conn.commit()
                return result
            except Exception:
                conn.rollback()
                raise


    # ==================== 회원 로그인 ====================
    def do_login(self, member_id:str, password:str) -> MemberDTO | None:
        with DBConnection.get_connection() as conn:
            member = self.dao.get_login_member(conn, member_id)  # 조회는 DAO에서
        # 아이디 없음 / 비밀번호 틀림 -> 실패
        if member is None or not verify_password(password, member.hash_password):
            return None
        # 해시를 지우고 회원 정보를 돌려줌 (성공)
        member.hash_password = ""
        return member
    

    # ==================== 전체 회원 목록 조회 ====================
    # --------- 관리자(ADMIN)만 가능 ---------
    def get_all(self, login_member:MemberDTO) -> list[MemberDTO]:
        if login_member.role_cd != "ADMIN":
            raise PermissionError("관리자만 회원 목록을 볼 수 있습니다.")
        with DBConnection.get_connection() as conn:
            return self.dao.get_all(conn)


     # ==================== 비밀번호 변경 ====================
     # --------- 로그인된 상태에서 본인 것만 가능 ---------
    def change_password(self, member_id:str, old_password:str, new_password:str, new_password_confirm:str) -> int:
        
        # 2) 새 비밀번호 확인
        # 새로 바꿀 비밀번호를 두 번 입력해서 서로 비교한다.
        if not new_password:
            raise ValueError("새 비밀번호를 입력하세요.")
        if not new_password_confirm:
            raise ValueError("새 비밀번호 확인을 입력하세요.")
        if new_password != new_password_confirm:
            raise ValueError("새 비밀번호가 서로 일치하지 않습니다.")

        # 1) 현재 비밀번호 확인 (모르면 로그인된 상태여도 비밀번호 변경 불가)
        with DBConnection.get_connection() as conn:
            try:
                member = self.dao.get_login_member(conn, member_id)
                # 회원이 없는 경우 / DB에 저장된 현재 해시값과 맞지 않는 경우
                if member is None or not verify_password(old_password, member.hash_password):
                    raise ValueError("현재 비밀번호가 올바르지 않습니다.")

                # 3) 새 비밀번호를 마찬가지로 해시로 바꿔 저장
                member.hash_password = hash_password(new_password)
                result = self.dao.update_password(conn, member)
                conn.commit()
                return result
            except Exception:
                conn.rollback()
                raise

from dataclasses import dataclass

@dataclass
class MemberDTO: 

    member_id: str = ""        # 회원ID (PK)
    member_name: str = ""      # 이름
    hash_password: str = ""    # 비밀번호(해시), 평문 저장 금지
    role_cd: str = "USER"      # 역할 - USER: 드론 조종사, ADMIN: 전체 관리자
    email: str = ""            # 이메일
    reg_dt: str = ""           # 가입일 (DAO에서 TO_CHAR로 변환한 문자열)
    no: int = 0                # 목록 순번 (페이징용, 테이블에는 없음)
    total_cnt: int = 0         # 검색된 전체 회원 수 (페이징용, 테이블에는 없음)


if __name__ == "__main__":
    member = MemberDTO(
        member_id="user01",
        member_name="이상무",
        hash_password="test_hash",
        email="lee@test.com",
    )

    print("member:", member)
    print(member.member_id)  # user01
    print(member.role_cd)    # USER (기본값)

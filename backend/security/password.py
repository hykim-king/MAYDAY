import os
import bcrypt

# =============== 1. 비밀번호를 해시로 저장 ===============
def hash_password(password: str)->str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


# =================== 2. 비밀번호 검증 ===================
# 저장된 솔트를 사용한다.
def verify_password(password:str, saved_hash:str) -> bool:
    return bcrypt.checkpw(password.encode("utf-8"), saved_hash.encode("utf-8"))


# ========== 3. 테스트 코드 ==========

if __name__ == "__main__":
    pass
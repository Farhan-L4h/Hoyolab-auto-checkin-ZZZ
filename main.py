import os

import requests
from discord_webhook import DiscordEmbed, DiscordWebhook
from dotenv import load_dotenv

from log import logging

load_dotenv()

GAME_DATA = {
    "hk4e_global": {
        "game_name": "Genshin Impact",
        "main": "Traveler",
        "act_id": "e202102251931481",
        "info_url": "https://sg-hk4e-api.hoyolab.com/event/sol/info",
        "reward_url": "https://sg-hk4e-api.hoyolab.com/event/sol/home",
        "sign_url": "https://sg-hk4e-api.hoyolab.com/event/sol/sign"
    },
    "hkrpg_global": {
        "game_name": "Honkai: Star Rail",
        "main": "Trailblazer",
        "act_id": "e202303301540311",
        "info_url": "https://sg-public-api.hoyolab.com/event/luna/hkrpg/os/info",
        "reward_url": "https://sg-public-api.hoyolab.com/event/luna/hkrpg/os/home",
        "sign_url": "https://sg-public-api.hoyolab.com/event/luna/hkrpg/os/sign"
    },
    "nap_global": {
        "game_name": "Zenless Zone Zero",
        "main": "Proxy",
        "act_id": "e202406031448091",
        "info_url": "https://sg-act-nap-api.hoyolab.com/event/luna/zzz/os/info",
        "reward_url": "https://sg-act-nap-api.hoyolab.com/event/luna/zzz/os/home",
        "sign_url": "https://sg-act-nap-api.hoyolab.com/event/luna/zzz/os/sign"
    },
}

class GameAccount:
    def __init__(self, game_biz, region_name, game_uid, level, nickname, region, **kwargs):
        self._game_biz = game_biz
        self._region_name = region_name.split(" ")[0]
        self._game_uid = game_uid
        self._level = level
        self._nickname = nickname
        self._region = region
        self.claimed_reward = None

    def get_game_biz(self):
        return self._game_biz

    def get_region_name(self):
        return self._region_name

    def get_game_uid(self):
        return self._game_uid

    def get_level(self):
        return self._level

    def get_nickname(self):
        return self._nickname

    def get_region(self):
        return self._region

    def get_claimed_reward(self):
        return self.claimed_reward

class CheckInInfo:
    def __init__(self, is_sign, total_sign_day, **kwargs):
        self._is_sign = is_sign
        self._total_sign_day = total_sign_day

    def is_signed_in(self):
        return self._is_sign

    def get_total_sign_day(self):
        return self._total_sign_day

class Reward:
    def __init__(self, name, cnt, icon, **kwargs):
        self._name = name
        self._cnt = cnt
        self._icon = icon
        self.game_name = None

    def get_name(self):
        return self._name

    def get_cnt(self):
        return self._cnt

    def get_icon(self):
        return self._icon

    def get_game_name(self):
        return self.game_name

class ApiClient:
    def __init__(self, headers):
        self.session = requests.Session()
        self.headers = headers

    def _request(self, url):
        try:
            response = self.session.get(url, headers=self.headers)
            response.raise_for_status()
            data = response.json()

            if not isinstance(data, dict) or "retcode" not in data or "data" not in data:
                raise RuntimeError(f"Unexpected JSON format from {url}")

            if data["retcode"] != 0:
                message = data.get("message", "No API message")
                raise RuntimeError(
                    f"HoYoLAB API error from {url}: "
                    f"retcode={data['retcode']}, message={message}"
                )

            return data
        except requests.exceptions.RequestException as e:
            logging.error(f"Request failed for {url}: {e}")
            return None

    def _check_json_format(self, data, url, required_fields):
        if not isinstance(data, dict):
            logging.error(f"Unexpected JSON format from {url}: expected an object")
            return False

        for field in required_fields:
            if isinstance(field, str):
                if field not in data:
                    logging.error(f"Unexpected JSON format from {url}: Missing field '{field}'")
                    return False
            elif isinstance(field, list):
                key = field[0]
                if key not in data:
                    logging.error(f"Unexpected JSON format from {url}: Missing field '{key}'")
                    return False
                value = data[key]
                if len(field) == 1:
                    if not isinstance(value, list):
                        logging.error(f"Unexpected JSON format from {url}: Field '{key}' is not a list")
                        return False
                else:
                    if not isinstance(value, dict):
                        logging.error(f"Unexpected JSON format from {url}: Field '{key}' is not an object")
                        return False
                    if not self._check_json_format(value, url, field[1:]):
                        return False

        return True

class HoyolabClient(ApiClient):
    def __init__(self, cookie):
        headers = {
            "Cookie": cookie,
            "User-Agent": os.environ.get("USER_AGENT", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/101.0.4951.64 Safari/537.36 Edg/101.0.1210.47"),
            "Referer": "https://act.hoyolab.com/",
            "Origin": "https://act.hoyolab.com/",
            "Accept-Encoding": "gzip, deflate, br"
        }
        super().__init__(headers)
        self.cookie = cookie

    def verify_cookie(self):
        url = "https://api-account-os.hoyolab.com/auth/api/getUserAccountInfoByLToken"
        res = self._request(url)
        if not res or res["retcode"] != 0:
            raise Exception("Invalid cookie")

    def get_game_accounts(self):
        logging.info("Scanning for Hoyoverse game account")
        url = "https://api-os-takumi.hoyolab.com/binding/api/getUserGameRolesByCookie"
        res = self._request(url)
        if not self._check_json_format(res, url, ["data", ["list"]]):
            details = ""
            if isinstance(res, dict):
                data = res.get("data")
                data_fields = sorted(data.keys()) if isinstance(data, dict) else "data is not an object"
                details = (
                    f" (retcode={res.get('retcode')}, "
                    f"message={res.get('message', 'No API message')}, "
                    f"data_fields={data_fields})"
                )
            raise RuntimeError(f"Could not read the Hoyoverse game account list{details}")

        accounts = [GameAccount(**account) for account in res["data"]["list"]]
        logging.info(f"Found {len(accounts)} game account(s)")
        return accounts

    def check_in(self, account):
        if account.get_game_biz() not in GAME_DATA:
            raise RuntimeError(f"Unsupported game account type: {account.get_game_biz()}")

        data = GAME_DATA[account.get_game_biz()]
        act_id = data["act_id"]
        game_name = data["game_name"]

        logging.info(f"Checking check-in status for {game_name}")
        info_res = self._request(f"{data['info_url']}?act_id={act_id}")
        if not self._check_json_format(info_res, data["info_url"], ["data"]):
            raise RuntimeError(f"Could not read check-in status for {game_name}")
        if not isinstance(info_res["data"], dict):
            raise RuntimeError(f"Check-in status data is empty for {game_name}")

        logging.info(f"Loading today's reward for {game_name}")
        rewards_res = self._request(f"{data['reward_url']}?act_id={act_id}")
        if not self._check_json_format(rewards_res, data["reward_url"], ["data", ["awards"]]):
            raise RuntimeError(f"Could not read reward list for {game_name}")

        info = CheckInInfo(**info_res["data"])
        rewards = [Reward(**reward) for reward in rewards_res["data"]["awards"]]

        if info.is_signed_in():
            logging.info(f"ALREADY CHECKED IN - {game_name} (day {info.get_total_sign_day()})")
            return "already"

        sign_res = self.session.post(f"{data['sign_url']}?act_id={act_id}", headers=self.headers)
        sign_res.raise_for_status()
        sign_res_json = sign_res.json()
        if "retcode" not in sign_res_json or sign_res_json["retcode"] != 0:
            raise RuntimeError(f"{game_name} claim rejected: {sign_res_json.get('message', 'Unknown error')}")

        reward_index = info.get_total_sign_day()
        if reward_index >= len(rewards):
            raise RuntimeError(f"Reward index unavailable for {game_name} (day {reward_index + 1})")

        reward = rewards[reward_index]
        reward.game_name = game_name
        account.claimed_reward = reward
        logging.info(
            f"CLAIM ACCEPTED - {game_name}: {reward.get_name()} x {reward.get_cnt()} "
            f"(day {reward_index + 1})"
        )
        return "claimed"

def send_discord_notification(webhook_url, account, reward):
    if not webhook_url:
        return

    webhook = DiscordWebhook(url=webhook_url)
    embed = DiscordEmbed(title=f"{reward.get_game_name()} Daily Check In", color="03b2f8")
    embed.set_author(
        name="Doctor Who Need",
        icon_url="https://media.discordapp.net/attachments/998960103766118503/1275905124102836306/idk-if-this-detail-about-dr-ratios-pose-is-true-but-here-v0-ynulkoybl7cc1.png?ex=66c796be&is=66c6453e&hm=cfff14c15e52d63a4dd089ec20fbc6f314d89f96842665e9bae78484c7ebd8e9&"
    )
    embed.set_thumbnail(url=reward.get_icon())
    embed.add_embed_field(name="UID", value=account.get_game_uid())
    embed.add_embed_field(name="Level", value=account.get_level())
    embed.add_embed_field(name="Name", value=account.get_nickname())
    embed.add_embed_field(name="Server", value=account.get_region_name())
    embed.add_embed_field(name="Reward", value=f"{reward.get_name()} x {reward.get_cnt()}")
    embed.set_footer(text="Hoyolab Auto Check-in")
    embed.set_timestamp()
    webhook.add_embed(embed)

    try:
        response = webhook.execute()
        if response.status_code != 200:
            logging.error(f"Failed to send Discord notification: {response.status_code} {response.content}")
    except Exception as e:
        logging.error(f"Failed to send Discord notification: {e}")

def check_in(client, accounts, webhook_url, account_number):
    failures = 0
    for game_number, account in enumerate(accounts, start=1):
        game_data = GAME_DATA.get(account.get_game_biz(), {})
        game_name = game_data.get("game_name", "Unknown game")
        logging.info(
            f"Account #{account_number}: checking {game_name} "
            f"({game_number}/{len(accounts)})"
        )
        try:
            client.check_in(account)
            if webhook_url and account.get_claimed_reward():
                send_discord_notification(webhook_url, account, account.get_claimed_reward())
        except Exception as e:
            logging.error(f"FAILED - account #{account_number}, {game_name}: {e}")
            failures += 1
    return failures

def run():
    logging.info("Hoyolab Auto Daily Check-in Starting ...")

    cookie = os.environ.get("COOKIE")
    if not cookie:
        raise Exception("COOKIE environment variable not set")

    webhook_url = os.environ.get("DISCORD_WEBHOOK")

    cookies = cookie.split('#')

    failures = 0
    for i, cookie in enumerate(cookies):
        account_number = i + 1
        logging.info(f"Processing account #{account_number} of {len(cookies)}")

        client = HoyolabClient(cookie)

        try:
            client.verify_cookie()
        except Exception as e:
            logging.error(f"FAILED - account #{account_number}: cookie verification failed: {e}")
            failures += 1
            continue

        try:
            accounts = client.get_game_accounts()
            if not accounts:
                logging.warning(f"No game accounts found for account #{account_number}")
                failures += 1
                continue
            failures += check_in(client, accounts, webhook_url, account_number)
        except Exception as e:
            logging.error(f"FAILED - account #{account_number}: {e}")
            failures += 1

    if failures:
        logging.error(f"Run finished with {failures} error(s); inspect the messages above")
        raise SystemExit(1)

    logging.info("Run finished: all returned game accounts are already checked in or were claimed successfully")

run()
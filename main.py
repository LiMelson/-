# main.py
import re
# 导入正确的变量名和类名
from config import MODEL, AGENT_SYSTEM_PROMPT, MAX_DISSATISFACTION, MAX_LOOP, MEMORY_COMPRESS_THRESHOLD
from llm_client import Your_Client
from tools import available_tools
# 初始化大模型客户端
llm = Your_Client(model=MODEL)

def travel_agent_core():
    """旅游推荐AI智能体（纯中文终端版·修复BUG）"""
    # 欢迎界面（纯中文）
    print("="*50)
    print("🏖️ 旅游推荐AI智能体（纯中文终端版）")
    print("="*50)
    print("✨ 功能：结合天气+偏好，多轮调整景点推荐")
    print("💡 提示：输入城市后，按指引反馈即可调整推荐")
    print("="*50)
    
    # 输入城市（纯中文）
    city = input("\n📌 请输入你想去的城市：").strip()
    if not city:
        print("❌ 城市名称不能为空！")
        return
    print(f"\n✅ 你输入的城市：{city}")
    
    # 初始化参数
    prompt_history = [f"用户请求：{city}"]
    user_preference = ""
    dissatisfaction_count = 0
    
    for i in range(MAX_LOOP):
        print(f"\n==================== 第{i+1}轮推荐 ====================")
        
        # 记忆压缩
        if len(prompt_history) > MEMORY_COMPRESS_THRESHOLD:
            prompt_history = prompt_history[-3:]
        
        # 构建Prompt（纯中文）
        full_prompt = f"当前用户偏好：{user_preference}\n" + "\n".join(prompt_history)
        
        # 调用大模型
        llm_output = llm.generate(full_prompt, system_prompt=AGENT_SYSTEM_PROMPT)
        retry_count = 0
        
        # 格式校验
        while "Thought:" not in llm_output or "Action:" not in llm_output:
            retry_count += 1
            if retry_count > 2:
                llm_output = "Thought: 无法生成有效思考\nAction: Finish[抱歉，暂时无法为你推荐，请稍后再试]"
                break
            print("⚠️ 模型输出格式错误，重新调用...")
            llm_output = llm.generate(full_prompt, system_prompt=AGENT_SYSTEM_PROMPT)
        
        # 截断多余内容
        match = re.search(r"(Thought:.*?Action:.*?)(?=\n\s*(?:Thought:|Action:|Observation:)|\Z)", llm_output, re.DOTALL)
        if match:
            llm_output = match.group(1).strip()
        
        # 打印思考过程（纯中文）
        print(f"\n💡 模型思考：\n{llm_output}")
        prompt_history.append(llm_output)
        
        # 解析Action
        action_match = re.search(r"Action: (.*)", llm_output, re.DOTALL)
        if not action_match:
            print("\n❌ 错误：未能解析到Action字段，请重试")
            return
        action_str = action_match.group(1).strip()
        
        # 连续不满意上限
        if dissatisfaction_count >= MAX_DISSATISFACTION:
            print("\n🔚 任务结束：很抱歉，未能为你找到满意的景点，建议更换城市或调整需求")
            return
        
        # 结束任务
        if action_str.startswith("Finish"):
            final_answer = re.match(r"Finish\[(.*)\]", action_str).group(1)
            print(f"\n🎉 任务完成，最终推荐：\n{final_answer}")
            return
        
        # 解析工具和参数
        try:
            tool_name = re.search(r"(\w+)\(", action_str).group(1)
            args_str = re.search(r"\((.*)\)", action_str).group(1)
            kwargs = dict(re.findall(r'(\w+)="([^"]*)"', args_str))
            
            # 更新用户偏好
            if "preference" in kwargs and kwargs["preference"]:
                user_preference = kwargs["preference"]
                print(f"\n📝 更新用户偏好：{user_preference}")
            
            # 工具校验
            if tool_name not in available_tools:
                print(f"\n❌ 错误：未定义的工具 '{tool_name}'，仅支持 get_weather、get_attraction")
                return
        except AttributeError:
            print("\n❌ 错误：Action格式解析失败（请检查工具调用格式是否为 工具名(参数=\"值\")）")
            return
        
        try:
            observation = available_tools[tool_name](**kwargs)
        except Exception as e:
            observation = f"工具调用异常：{str(e)}"
        
        # 打印工具结果（纯中文）
        print(f"\n📊 工具执行结果：\n{observation}")
        prompt_history.append(f"Observation: {observation}")
        
        # 错误处理
        if "错误" in observation or "异常" in observation:
            print("\n请检查网络是否在线或输入城市是否正确，任务终止")
            return
        
        # 推荐景点后等待反馈（核心BUG修复）
        if tool_name == "get_attraction":
            # 输入反馈
            while True:
                feedback = input("\n你对推荐结果满意吗？（满意/不满意+理由）：").strip()
                if feedback:
                    break
                print("未检测到你的反馈，请重新输入！")
            
            # 记录反馈
            prompt_history.append(f"Feedback:{feedback}")
            
            # ========== 彻底修复BUG：严格判断反馈 ==========
            if feedback.startswith("满意"):
                print("\n任务结束：感谢认可，祝你旅途愉快！")
                return
            # 反馈以“不满意”开头，判定为不满意
            elif feedback.startswith("不满意"):
                dissatisfaction_count += 1
                print(f"\n已连续不满意{dissatisfaction_count}次，最多可不满意{MAX_DISSATISFACTION}次")
                continue
            # 其他反馈（无明确开头），提示用户规范输入
            else:
                print("\n请输入以“满意”或“不满意”开头的反馈（例如：满意，推荐很实用；不满意，太远）")
                continue
# 程序入口
if __name__ == "__main__":
    travel_agent_core()
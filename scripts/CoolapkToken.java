import org.mindrot.jbcrypt.BCrypt;
import java.util.Base64;
import java.security.MessageDigest;
import java.nio.charset.StandardCharsets;

/**
 * 酷安 API Token 生成器
 * 
 * 使用方法:
 *   javac -cp jbcrypt-0.4.jar CoolapkToken.java
 *   java -cp .:jbcrypt-0.4.jar CoolapkToken [device_code]
 * 
 * 如果不提供 device_code，将使用默认值
 */
public class CoolapkToken {
    
    private static final String APP_LABEL = "token://com.coolapk.market/dcf01e569c1e3db93a3d0fcf191a622c";
    private static final String APP_ID = "com.coolapk.market";
    
    public static String md5(String input) {
        try {
            MessageDigest md = MessageDigest.getInstance("MD5");
            byte[] digest = md.digest(input.getBytes(StandardCharsets.UTF_8));
            StringBuilder sb = new StringBuilder();
            for (byte b : digest) {
                sb.append(String.format("%02x", b & 0xff));
            }
            return sb.toString();
        } catch (Exception e) {
            return "";
        }
    }
    
    public static String base64(String input) {
        // c001apk 的 Utils.getBase64() 默认会去掉 padding "="。
        // 酷安 token 的 bcrypt salt 对 base64TimeStamp 很敏感，保留 padding 会导致 1004 请求验证错误。
        return Base64.getEncoder()
            .encodeToString(input.getBytes(StandardCharsets.UTF_8))
            .replace("=", "");
    }
    
    public static String getTokenV2(String deviceCode) {
        // 时间戳 (秒，带小数)
        String timeStamp = String.valueOf(System.currentTimeMillis() / 1000.0f);
        
        // Base64 编码时间戳
        String base64TimeStamp = base64(timeStamp);
        
        // MD5 时间戳
        String md5TimeStamp = md5(timeStamp);
        
        // MD5 设备码
        String md5DeviceCode = md5(deviceCode);
        
        // 组合 token 字符串
        String token = APP_LABEL + "?" + md5TimeStamp + "$" + md5DeviceCode + "&" + APP_ID;
        
        // Base64 编码 token
        String base64Token = base64(token);
        
        // MD5 Base64 Token
        String md5Base64Token = md5(base64Token);
        
        // MD5 Token
        String md5Token = md5(token);
        
        // 生成 BCrypt salt
        // 格式: $2a$10$<base64_timestamp>/<md5_token>
        // 取前 31 个字符，然后加上 'u'
        String saltStr = "$2a$10$" + base64TimeStamp + "/" + md5Token;
        String bcryptSalt = saltStr.substring(0, 31) + "u";
        
        // BCrypt 加密
        String bcryptResult = BCrypt.hashpw(md5Base64Token, bcryptSalt);
        
        // 替换前缀: $2a$ -> $2y
        bcryptResult = "$2y" + bcryptResult.substring(3);
        
        // Base64 编码最终结果
        String finalToken = "v2" + base64(bcryptResult);
        
        return finalToken;
    }
    
    public static void main(String[] args) {
        String deviceCode = args.length > 0 ? args[0] : "default_public_device_code";
        String token = getTokenV2(deviceCode);
        System.out.println(token);
    }
}

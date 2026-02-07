import appLogo from "../../assets/applogo.svg";

export const AnswerIcon = () => {
    return (
        <img
            src={appLogo}
            alt=""
            aria-hidden="true"
            style={{ width: 28, height: 28, objectFit: "contain" }}
        />
    );
};
